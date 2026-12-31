// ShowroomMirrorProxy.cs  -  must stay in an "Editor" folder.
// Builds a light copy of a hall for the floor mirror: one mesh, one material, one draw call.
// The floor shows only a faint, soft reflection, so small ornaments and thin mouldings are left out.
#if UNITY_EDITOR
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class ShowroomMirrorProxy
{
    public class Lamp { public Vector3 at; public float size; public bool round; public Color glow; }

    // Points closer than this (metres) become one point; pieces smaller than SmallPiece (square metres) are left out.
    // Bigger = fewer triangles. Light strips keep their shape, because they are what the eye finds in the floor.
    const float LightCell = 0.04f, SmallPiece = 0.1f;
    const float Hidden = 0.15f;         // surfaces with less than this part of the average light lie inside furniture and walls: left out
    static readonly float[] Cells = { 0.1f, 0.12f, 0.14f, 0.16f, 0.18f, 0.2f, 0.225f, 0.25f, 0.3f };       // the finest one inside the budget is used
    static int Budget(long triangles) => Mathf.Max(4500, (int)(triangles / 7));

    class Part
    {
        public Vector3[] at;                // world
        public Vector2[] lightUV;
        public int[] index;
        public float[] weight;              // area around each point
        public Color average, emission;
        public bool plants, glows;
        public (bool, Vector3Int) Key(int i, float cell) => (glows, Vector3Int.FloorToInt(at[i] / (glows ? LightCell : cell)));
    }

    class Builder
    {
        // One place per cell for the whole hall, so neighbouring pieces keep touching. The corner of the biggest surface wins.
        public readonly Dictionary<(bool, Vector3Int), (float weight, Vector3 at)> places = new Dictionary<(bool, Vector3Int), (float, Vector3)>();
        public readonly List<Vector3> at = new List<Vector3>();
        public readonly List<Vector2> lightUV = new List<Vector2>();
        public readonly List<Color> colour = new List<Color>();
        public readonly List<int> index = new List<int>();
        public int Add(Vector3 p, Vector2 uv, Color c) { at.Add(p); lightUV.Add(uv); colour.Add(c); return at.Count - 1; }
    }

    // floor = height of the mirror. Everything that lies in it or below it is left out.
    public static MeshRenderer Build(GameObject hall, Transform rig, string meshPath, string materialPath, IEnumerable<Lamp> lamps, float floor, int layer, out Color backdrop)
    {
        Builder b = null;
        var averages = new Dictionary<Material, Color>();
        var parts = new List<Part>();
        Texture light = null;
        Color[] lightPixels = null;
        float dark = 0f;
        long before = 0;
        foreach (MeshRenderer r in hall.GetComponentsInChildren<MeshRenderer>(true))
        {
            Mesh mesh = r.GetComponent<MeshFilter>().sharedMesh;
            for (int s = 0; s < mesh.subMeshCount; s++)
            {
                Material m = r.sharedMaterials[s];
                if (!m.HasProperty("_LightMap")) continue;                                      // glass
                if (light == null) { light = m.GetTexture("_LightMap"); lightPixels = Pixels(light, 1024); dark = Hidden * lightPixels.Average(c => c.grayscale); }
                if (!averages.TryGetValue(m, out Color average)) averages[m] = average = Average(m);
                before += mesh.GetIndexCount(s) / 3;
                parts.Add(Read(mesh, s, r.localToWorldMatrix, average, m.GetColor("_EmissionColor"), m.name.Contains("Plants"), floor, lightPixels, dark));
            }
        }
        float cell = 0f;
        foreach (float c in Cells)
        {
            cell = c;
            b = new Builder();
            foreach (Part part in parts)
                foreach (int i in part.index)
                    if (!b.places.TryGetValue(part.Key(i, c), out var place) || part.weight[i] > place.weight) b.places[part.Key(i, c)] = (part.weight[i], part.at[i]);
            foreach (Part part in parts) AddPart(b, part, c, lightPixels);
            if (b.index.Count / 3 <= Budget(before)) break;
        }
        backdrop = Backdrop(b, lightPixels);
        foreach (Lamp l in lamps) AddLamp(b, l);

        // keep only the points that are still used
        int[] used = b.index.Distinct().ToArray();
        var renumber = new Dictionary<int, int>();
        foreach (int i in used) renumber[i] = renumber.Count;

        var result = new Mesh { name = "Mirror Proxy", indexFormat = used.Length > 65535 ? IndexFormat.UInt32 : IndexFormat.UInt16 };
        result.SetVertices(used.Select(i => b.at[i]).ToList());
        result.SetUVs(0, used.Select(i => b.lightUV[i]).ToList());
        result.SetColors(used.Select(i => b.colour[i]).ToList());
        result.SetTriangles(b.index.Select(i => renumber[i]).ToList(), 0);
        result.RecalculateBounds();
        MeshUtility.Optimize(result);
        var data = new SerializedObject(result);
        data.FindProperty("m_IsReadable").boolValue = false;                                    // no second copy in memory
        data.ApplyModifiedPropertiesWithoutUndo();
        AssetDatabase.DeleteAsset(meshPath);
        AssetDatabase.CreateAsset(result, meshPath);

        var shader = Shader.Find("Showroom/Mirror Proxy");
        var material = AssetDatabase.LoadAssetAtPath<Material>(materialPath);
        if (material == null) { material = new Material(shader); AssetDatabase.CreateAsset(material, materialPath); }
        material.shader = shader;
        material.SetTexture("_LightMap", light);
        EditorUtility.SetDirty(material);

        var go = new GameObject("Mirror Proxy", typeof(MeshFilter), typeof(MeshRenderer)) { layer = layer };
        go.transform.SetParent(rig, false);
        go.GetComponent<MeshFilter>().sharedMesh = result;
        var renderer = go.GetComponent<MeshRenderer>();
        renderer.sharedMaterial = material;
        renderer.shadowCastingMode = ShadowCastingMode.Off;
        renderer.receiveShadows = false;
        renderer.lightProbeUsage = LightProbeUsage.Off;
        renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
        Debug.Log("[" + hall.name + "] MIRROR OK: triangles " + before + " -> " + b.index.Count / 3 + ", vertices=" + used.Length + ", cell=" + cell + " m, 1 draw call");
        return renderer;
    }

    static Part Read(Mesh mesh, int subMesh, Matrix4x4 place, Color average, Color emission, bool plants, float floor, Color[] light, float dark)
    {
        var part = new Part { at = mesh.vertices, lightUV = mesh.uv2, average = average, emission = emission, plants = plants, glows = emission.maxColorComponent > 0.01f };
        for (int i = 0; i < part.at.Length; i++) part.at[i] = place.MultiplyPoint3x4(part.at[i]);
        part.weight = new float[part.at.Length];
        bool mirrored = place.determinant < 0f;
        int[] t = mesh.GetTriangles(subMesh);
        var index = new List<int>();
        for (int i = 0; i < t.Length; i += 3)
        {
            int x = t[i], y = t[i + (mirrored ? 2 : 1)], z = t[i + (mirrored ? 1 : 2)];
            if (Mathf.Max(part.at[x].y, part.at[y].y, part.at[z].y) < floor + 0.02f) continue;
            Vector3 cross = Vector3.Cross(part.at[y] - part.at[x], part.at[z] - part.at[x]);
            float area = cross.magnitude / 2f;
            if (area < 1e-8f || !plants && cross.y / 2f > 0.95f * area) continue;                // faces up: the floor never sees it
            if (!part.glows && Sample(light, (part.lightUV[x] + part.lightUV[y] + part.lightUV[z]) / 3f).grayscale < dark) continue;
            part.weight[x] += area; part.weight[y] += area; part.weight[z] += area;
            index.Add(x); index.Add(y); index.Add(z);
        }
        part.index = index.ToArray();
        return part;
    }

    static void AddPart(Builder b, Part part, float cell, Color[] light)
    {
        int[] t = part.index;
        // islands: pieces of the light map. Points are only joined inside one island, so the light stays in place.
        var parent = Enumerable.Range(0, part.at.Length).ToArray();
        int Root(int i) { while (parent[i] != i) i = parent[i] = parent[parent[i]]; return i; }
        if (!part.plants)
            for (int i = 0; i < t.Length; i += 3) { parent[Root(t[i + 1])] = Root(t[i]); parent[Root(t[i + 2])] = Root(t[i]); }

        var joined = new Dictionary<(int, (bool, Vector3Int)), int>();
        int Point(int i)
        {
            var key = (part.plants ? 0 : Root(i), part.Key(i, cell));
            if (joined.TryGetValue(key, out int now)) return now;
            Color c = part.average;
            if (part.glows) { c = part.emission; c.a = 1f; }
            else if (part.plants) { c = part.average * Sample(light, part.lightUV[i]); c.a = 1f; }     // leaves are joined freely: light per point
            else c.a = 0f;
            return joined[key] = b.Add(b.places[part.Key(i, cell)].at, part.lightUV[i], c);
        }
        var known = new HashSet<(int, int, int)>();
        var kept = new List<(int island, int x, int y, int z)>();
        var area = new Dictionary<int, float>();
        for (int i = 0; i < t.Length; i += 3)
        {
            int x = Point(t[i]), y = Point(t[i + 1]), z = Point(t[i + 2]);
            if (x == y || y == z || z == x) continue;
            int low = Mathf.Min(x, y, z);
            if (!known.Add(low == x ? (x, y, z) : low == y ? (y, z, x) : (z, x, y))) continue;
            int island = part.plants ? 0 : Root(t[i]);
            area.TryGetValue(island, out float sum);
            area[island] = sum + Vector3.Cross(b.at[y] - b.at[x], b.at[z] - b.at[x]).magnitude / 2f;
            kept.Add((island, x, y, z));
        }
        foreach (var k in kept.Where(k => part.glows || part.plants || area[k.island] > SmallPiece))
        {
            b.index.Add(k.x); b.index.Add(k.y); b.index.Add(k.z);
        }
    }

    // Average colour of the hall: what a gap in the copy shows.
    static Color Backdrop(Builder b, Color[] light)
    {
        Color sum = Color.clear;
        float total = 0f;
        for (int i = 0; i < b.index.Count; i += 3)
        {
            int x = b.index[i], y = b.index[i + 1], z = b.index[i + 2];
            if (b.colour[x].a > 0f) continue;
            float area = Vector3.Cross(b.at[y] - b.at[x], b.at[z] - b.at[x]).magnitude / 2f;
            sum += b.colour[x] * Sample(light, (b.lightUV[x] + b.lightUV[y] + b.lightUV[z]) / 3f) * area;
            total += area;
        }
        sum /= Mathf.Max(total, 1e-6f);
        sum.a = 1f;
        return sum;
    }

    // A lamp faces down.
    static void AddLamp(Builder b, Lamp l)
    {
        int n = l.round ? 24 : 4, first = b.at.Count;
        float r = l.round ? l.size / 2f : l.size / Mathf.Sqrt(2f);
        Color c = l.glow;
        c.a = 1f;
        for (int i = 0; i < n; i++)
        {
            float a = (i + 0.5f) / n * 2f * Mathf.PI;
            b.Add(l.at + new Vector3(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r), Vector2.zero, c);
        }
        for (int i = 1; i < n - 1; i++) { b.index.Add(first); b.index.Add(first + i); b.index.Add(first + i + 1); }
    }

    static Color Average(Material m)
    {
        Color tint = m.GetColor("_BaseColor").linear;
        Texture t = m.GetTexture("_BaseMap");
        if (t == null) return tint;
        Color[] p = Pixels(t, 64);
        return new Color(p.Average(c => c.r) * tint.r, p.Average(c => c.g) * tint.g, p.Average(c => c.b) * tint.b);
    }

    static Color Sample(Color[] pixels, Vector2 uv)
    {
        int n = Mathf.RoundToInt(Mathf.Sqrt(pixels.Length));
        return pixels[Mathf.Clamp((int)(uv.y * n), 0, n - 1) * n + Mathf.Clamp((int)(uv.x * n), 0, n - 1)];
    }

    // Linear colours of a texture that is not readable, at a smaller size.
    static Color[] Pixels(Texture t, int size)
    {
        RenderTexture target = RenderTexture.GetTemporary(size, size, 0, RenderTextureFormat.ARGBFloat, RenderTextureReadWrite.Linear), old = RenderTexture.active;
        Graphics.Blit(t, target);
        RenderTexture.active = target;
        var copy = new Texture2D(size, size, TextureFormat.RGBAFloat, false, true);
        copy.ReadPixels(new Rect(0, 0, size, size), 0, 0);
        copy.Apply();
        RenderTexture.active = old;
        RenderTexture.ReleaseTemporary(target);
        Color[] pixels = copy.GetPixels();
        Object.DestroyImmediate(copy);
        return pixels;
    }
}
#endif
