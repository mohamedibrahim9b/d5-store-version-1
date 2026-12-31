// ShowroomMirrorProxy.cs  -  must stay in an "Editor" folder.
// Builds a light copy of a hall for the floor mirror: one mesh, one material, one draw call.
// The floor shows only a faint, soft reflection, so small ornaments and thin mouldings are left out.
// It holds only what the hall really has. The soft area lamps of Blender have no body: as white panels in the floor, with
// nothing above them, they looked like a fault that follows the visitor.
#if UNITY_EDITOR
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class ShowroomMirrorProxy
{
    const float SmallPiece = 0.05f;     // square metres: smaller pieces are left out. Light strips stay, they are what the eye finds in the floor
    const float LeafCell = 0.12f;       // leaves closer than this (metres) become one
    const float Hidden = 0.15f;         // surfaces with less than this part of the average light lie inside furniture and walls: left out
    const double Exact = 1e-6;          // changes of the shape that nobody can see are always made
    static int Budget(long triangles) => Mathf.Max(5000, (int)(triangles / 6));

    class Part
    {
        public Vector3[] at;                // world
        public Vector2[] lightUV;
        public int[] index;
        public Color average, emission;
        public bool plants, glows;
    }

    class Builder
    {
        public readonly List<Vector3> at = new List<Vector3>();
        public readonly List<Vector2> lightUV = new List<Vector2>();
        public readonly List<Color> colour = new List<Color>();
        public readonly List<int> index = new List<int>();
        public int Add(Vector3 p, Vector2 uv, Color c) { at.Add(p); lightUV.Add(uv); colour.Add(c); return at.Count - 1; }
    }

    // floor = height of the mirror. Everything that lies in it or below it is left out.
    public static MeshRenderer Build(GameObject hall, Transform rig, string meshPath, string materialPath, float floor, out Color backdrop)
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
        foreach (Part part in parts.Where(p => p.glows)) BringForward(part);
        b = new Builder();
        foreach (Part part in parts.Where(p => p.plants)) AddPlants(b, part, lightPixels);
        AddSurfaces(b, parts.Where(p => !p.plants).ToList(), Budget(before));
        backdrop = Backdrop(b, lightPixels);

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

        var go = new GameObject("Mirror Proxy", typeof(MeshFilter), typeof(MeshRenderer));
        go.transform.SetParent(rig, false);
        go.GetComponent<MeshFilter>().sharedMesh = result;
        var renderer = go.GetComponent<MeshRenderer>();
        renderer.sharedMaterial = material;
        renderer.shadowCastingMode = ShadowCastingMode.Off;
        renderer.receiveShadows = false;
        renderer.lightProbeUsage = LightProbeUsage.Off;
        renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
        Debug.Log("[" + hall.name + "] MIRROR OK: triangles " + before + " -> " + b.index.Count / 3 + ", vertices=" + used.Length + ", 1 draw call");
        return renderer;
    }

    static Part Read(Mesh mesh, int subMesh, Matrix4x4 place, Color average, Color emission, bool plants, float floor, Color[] light, float dark)
    {
        var part = new Part { at = mesh.vertices, lightUV = mesh.uv2, average = average, emission = emission, plants = plants, glows = emission.maxColorComponent > 0.01f };
        for (int i = 0; i < part.at.Length; i++) part.at[i] = place.MultiplyPoint3x4(part.at[i]);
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
            index.Add(x); index.Add(y); index.Add(z);
        }
        part.index = index.ToArray();
        return part;
    }

    // Walls, ceilings, furniture: whole pieces that are too small go, the rest is simplified together so neighbours keep touching.
    static void AddSurfaces(Builder b, List<Part> parts, int most)
    {
        var mesh = new ShowroomSimplify();
        var source = new List<(Part part, int point)>();
        for (int k = 0; k < parts.Count; k++)
        {
            Part part = parts[k];
            int[] t = part.index, piece = Pieces(part);
            var area = new float[part.at.Length];
            for (int i = 0; i < t.Length; i += 3)
                area[piece[t[i]]] += Vector3.Cross(part.at[t[i + 1]] - part.at[t[i]], part.at[t[i + 2]] - part.at[t[i]]).magnitude / 2f;
            // corners with the same place and the same spot in the light map are one
            var known = new Dictionary<(Vector3Int, Vector2Int), int>();
            int Corner(int i)
            {
                var key = (Vector3Int.RoundToInt(part.at[i] * 2000f), Vector2Int.RoundToInt(part.lightUV[i] * 8192f));
                if (known.TryGetValue(key, out int corner)) return corner;
                source.Add((part, i));
                return known[key] = mesh.Corner(part.at[i], k);
            }
            for (int i = 0; i < t.Length; i += 3)
                if (part.glows || area[piece[t[i]]] > SmallPiece) mesh.Triangle(Corner(t[i]), Corner(t[i + 1]), Corner(t[i + 2]));
        }
        var place = new Dictionary<int, int>();
        foreach (int corner in mesh.Run(most, Exact))
        {
            if (!place.TryGetValue(corner, out int point))
            {
                Part part = source[corner].part;
                Color c = part.glows ? part.emission : part.average;
                c.a = part.glows ? 1f : 0f;
                place[corner] = point = b.Add(mesh.Place(corner), part.lightUV[source[corner].point], c);
            }
            b.index.Add(point);
        }
    }

    // Light strips lie 2 mm in front of a wall. The simplified wall can lie further out than that, and the strip breaks into dots.
    static void BringForward(Part part)
    {
        const float Way = 0.01f;            // metres
        int[] t = part.index;
        var front = new Dictionary<Vector3Int, Vector3>();
        Vector3Int Key(int i) => Vector3Int.RoundToInt(part.at[i] * 2000f);
        for (int i = 0; i < t.Length; i += 3)
        {
            Vector3 n = Vector3.Cross(part.at[t[i + 1]] - part.at[t[i]], part.at[t[i + 2]] - part.at[t[i]]);
            for (int k = 0; k < 3; k++) { front.TryGetValue(Key(t[i + k]), out Vector3 sum); front[Key(t[i + k])] = sum + n; }
        }
        part.at = part.at.Select((p, i) => front.TryGetValue(Vector3Int.RoundToInt(p * 2000f), out Vector3 n) ? p + n.normalized * Way : p).ToArray();
    }

    // For every point the number of the connected piece it belongs to.
    static int[] Pieces(Part part)
    {
        int[] t = part.index, parent = Enumerable.Range(0, part.at.Length).ToArray();
        int Root(int i) { while (parent[i] != i) i = parent[i] = parent[parent[i]]; return i; }
        for (int i = 0; i < t.Length; i += 3) { parent[Root(t[i + 1])] = Root(t[i]); parent[Root(t[i + 2])] = Root(t[i]); }
        return parent.Select((_, i) => Root(i)).ToArray();
    }

    // Leaves are joined freely, with their light in the colour of each point.
    static void AddPlants(Builder b, Part part, Color[] light)
    {
        int[] t = part.index;
        var joined = new Dictionary<Vector3Int, int>();
        int Point(int i)
        {
            Vector3Int key = Vector3Int.FloorToInt(part.at[i] / LeafCell);
            if (joined.TryGetValue(key, out int now)) return now;
            Color c = part.average * Sample(light, part.lightUV[i]);
            c.a = 1f;
            return joined[key] = b.Add(part.at[i], part.lightUV[i], c);
        }
        var known = new HashSet<(int, int, int)>();
        for (int i = 0; i < t.Length; i += 3)
        {
            int x = Point(t[i]), y = Point(t[i + 1]), z = Point(t[i + 2]);
            if (x == y || y == z || z == x) continue;
            int low = Mathf.Min(x, y, z);
            if (!known.Add(low == x ? (x, y, z) : low == y ? (y, z, x) : (z, x, y))) continue;
            b.index.Add(x); b.index.Add(y); b.index.Add(z);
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
