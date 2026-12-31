// ShowroomFarSigns.cs  -  must stay in an "Editor" folder.
// Takes pictures of every sign with solid letters, and hangs them in front of it for visitors who stand further away.
// Works for every part of a hall whose name starts with "Sign_" (its own object: list it under PIVOTS in hall.py).
// One draw call for all signs of a hall. See ShowroomFarSign.shader for the reason.
#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

public static class ShowroomFarSigns
{
    const int W = 1024, H = 256, Fine = 4;                  // one picture, and how many times finer it is drawn first
    const float Side = 1.732f;                              // the side pictures are taken 60 degrees from the front
    const float Way = 5f, EyeHeight = 1.62f;                // metres from the wall, where visitors usually stand
    const float Margin = 0.04f, Gap = 0.003f, Thickest = 0.2f;

    class Sign { public Mesh mesh; public Material[] materials; public Matrix4x4 place; public Vector3 middle, right, up, outward; public float wide, high; }

    // The colours of the hall must be in place (ShowroomPictureTable) and room = its middle. Returns null for a hall without such signs.
    public static MeshRenderer Build(GameObject hall, Transform rig, Vector3 room, string files)
    {
        List<Sign> signs = hall.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name.StartsWith("Sign_"))
            .Select(r => Read(r, room)).Where(s => s != null).ToList();
        if (signs.Count == 0) return null;

        var sheet = new Texture2D(W, H * signs.Count * 3, TextureFormat.RGBA32, false);
        int slice = 0;
        foreach (Sign s in signs)
            foreach (float side in new[] { 0f, -Side, Side })
                Take(s, side, sheet, slice++);
        string picturePath = files + "_Signs.png";
        File.WriteAllBytes(picturePath, sheet.EncodeToPNG());
        Object.DestroyImmediate(sheet);

        AssetDatabase.DeleteAsset(files + "_Signs.asset");
        Mesh mesh = Hang(signs);
        AssetDatabase.CreateAsset(mesh, files + "_Signs.asset");
        var material = AssetDatabase.LoadAssetAtPath<Material>(files + "_Signs.mat");
        if (material == null) { material = new Material(Shader.Find("Showroom/Far Sign")); AssetDatabase.CreateAsset(material, files + "_Signs.mat"); }
        material.shader = Shader.Find("Showroom/Far Sign");
        material.SetTexture("_Pictures", Import(picturePath, signs.Count * 3));
        material.SetFloat("_Side", Side);
        EditorUtility.SetDirty(material);

        var go = new GameObject("Far Signs", typeof(MeshFilter), typeof(MeshRenderer));
        go.transform.SetParent(rig, false);
        go.GetComponent<MeshFilter>().sharedMesh = mesh;
        var r = go.GetComponent<MeshRenderer>();
        r.sharedMaterial = material;
        r.shadowCastingMode = ShadowCastingMode.Off;
        r.receiveShadows = false;
        r.lightProbeUsage = LightProbeUsage.Off;
        r.reflectionProbeUsage = ReflectionProbeUsage.Off;
        Debug.Log("[" + hall.name + "] FAR SIGNS OK: " + signs.Count + " signs, 1 draw call");
        return r;
    }

    // A sign is a flat upright thing. Its thin side points into the hall.
    static Sign Read(MeshRenderer r, Vector3 room)
    {
        Mesh mesh = r.GetComponent<MeshFilter>().sharedMesh;
        if (mesh == null || r.sharedMaterials.Any(m => m == null || !m.HasProperty("_LightMap"))) return null;      // already a picture
        Matrix4x4 place = r.localToWorldMatrix;
        Vector3[] at = mesh.vertices.Select(p => place.MultiplyPoint3x4(p)).ToArray();
        // the direction that most of its surface faces
        Vector3[] normals = mesh.normals.Select(n => place.MultiplyVector(n).normalized).ToArray();
        int[] t = mesh.triangles;
        var faces = new Dictionary<Vector3Int, float>();
        for (int i = 0; i < t.Length; i += 3)
        {
            Vector3 n = Vector3.ProjectOnPlane(normals[t[i]], Vector3.up).normalized;
            Vector3Int key = Vector3Int.RoundToInt(n * 50f);
            faces.TryGetValue(key, out float area);
            faces[key] = area + Vector3.Cross(at[t[i + 1]] - at[t[i]], at[t[i + 2]] - at[t[i]]).magnitude;
        }
        Vector3 outward = ((Vector3)faces.OrderByDescending(f => f.Value).First(f => f.Key != Vector3Int.zero).Key).normalized;
        Vector3 middle = at.Aggregate(Vector3.zero, (a, b) => a + b) / at.Length;
        if (Vector3.Dot(room - middle, outward) < 0f) outward = -outward;
        Vector3 right = Vector3.Cross(outward, Vector3.up).normalized;                      // to the right of somebody who reads it
        float x0 = at.Min(p => Vector3.Dot(p, right)), x1 = at.Max(p => Vector3.Dot(p, right)), y0 = at.Min(p => p.y), y1 = at.Max(p => p.y);
        float front = at.Max(p => Vector3.Dot(p, outward)), back = at.Min(p => Vector3.Dot(p, outward));
        if (front - back > Thickest) { Debug.LogWarning("[" + r.name + "] is not flat: no picture for the distance."); return null; }
        return new Sign { mesh = mesh, materials = r.sharedMaterials, place = place, right = right, up = Vector3.up, outward = outward,
                          middle = right * (x0 + x1) / 2f + Vector3.up * (y0 + y1) / 2f + outward * (front + Gap), wide = x1 - x0 + 2f * Margin, high = y1 - y0 + 2f * Margin };
    }

    // The sign exactly as it looks from one place, stretched onto its own front: a lens that is shifted to the frame of the sign.
    static void Take(Sign s, float side, Texture2D sheet, int slice)
    {
        Vector3 eye = s.middle + s.outward * Way + s.right * side * Way;
        eye.y = Mathf.Min(EyeHeight, s.middle.y);
        Vector3 to = s.middle - eye;
        float x = Vector3.Dot(to, s.right), y = Vector3.Dot(to, s.up), near = Way - 0.02f, k = near / Way;
        Matrix4x4 lens = Matrix4x4.Frustum((x - s.wide / 2f) * k, (x + s.wide / 2f) * k, (y - s.high / 2f) * k, (y + s.high / 2f) * k, near, Way + 1f);
        Matrix4x4 view = Matrix4x4.Scale(new Vector3(1f, 1f, -1f)) * Matrix4x4.TRS(eye, Quaternion.LookRotation(-s.outward, s.up), Vector3.one).inverse;

        var fine = new RenderTexture(W * Fine, H * Fine, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 8 };
        var half = new RenderTexture(W * Fine / 2, H * Fine / 2, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        var last = new RenderTexture(W, H, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        var steps = new CommandBuffer { name = "Far Sign" };
        steps.SetRenderTarget(fine);
        steps.ClearRenderTarget(true, true, Color.clear);
        steps.SetViewProjectionMatrices(view, lens);
        steps.SetGlobalVector("_WorldSpaceCameraPos", eye);
        for (int i = 0; i < s.mesh.subMeshCount; i++) steps.DrawMesh(s.mesh, s.place, s.materials[i], i, 0);
        steps.Blit(fine, half);
        steps.Blit(half, last);
        Graphics.ExecuteCommandBuffer(steps);
        steps.Release();
        RenderTexture old = RenderTexture.active;
        RenderTexture.active = last;
        sheet.ReadPixels(new Rect(0, 0, W, H), 0, sheet.height - (slice + 1) * H);          // the first picture is at the top
        RenderTexture.active = old;
        foreach (RenderTexture t in new[] { fine, half, last }) { t.Release(); Object.DestroyImmediate(t); }
    }

    static Mesh Hang(List<Sign> signs)
    {
        var at = new List<Vector3>();
        var normal = new List<Vector3>();
        var tangent = new List<Vector4>();
        var uv = new List<Vector3>();
        var size = new List<Vector2>();
        var index = new List<int>();
        for (int k = 0; k < signs.Count; k++)
        {
            Sign s = signs[k];
            int first = at.Count;
            foreach (Vector2 c in new[] { new Vector2(0, 0), new Vector2(0, 1), new Vector2(1, 1), new Vector2(1, 0) })
            {
                at.Add(s.middle + s.right * (c.x - 0.5f) * s.wide + s.up * (c.y - 0.5f) * s.high);
                normal.Add(s.outward);
                tangent.Add(new Vector4(s.right.x, s.right.y, s.right.z, 1f));
                uv.Add(new Vector3(c.x, c.y, k * 3));
                size.Add(new Vector2(s.wide, s.high));
            }
            index.AddRange(new[] { first, first + 1, first + 2, first, first + 2, first + 3 });
        }
        var mesh = new Mesh { name = "Far Signs" };
        mesh.SetVertices(at);
        mesh.SetNormals(normal);
        mesh.SetTangents(tangent);
        mesh.SetUVs(0, uv);
        mesh.SetUVs(1, size);
        mesh.SetTriangles(index, 0);
        mesh.RecalculateBounds();
        return mesh;
    }

    static Texture Import(string path, int pictures)
    {
        AssetDatabase.ImportAsset(path);
        var t = (TextureImporter)AssetImporter.GetAtPath(path);
        var s = new TextureImporterSettings();
        t.ReadTextureSettings(s);
        s.textureShape = TextureImporterShape.Texture2DArray;
        s.flipbookColumns = 1;
        s.flipbookRows = pictures;
        s.sRGBTexture = true;
        s.alphaSource = TextureImporterAlphaSource.FromInput;
        s.alphaIsTransparency = false;                      // the colours are multiplied already
        s.mipmapEnabled = true;
        s.wrapMode = TextureWrapMode.Clamp;
        s.filterMode = FilterMode.Trilinear;
        s.aniso = 8;                                        // most signs are seen from the side
        s.npotScale = TextureImporterNPOTScale.None;
        t.SetTextureSettings(s);
        t.maxTextureSize = 8192;
        t.textureCompression = TextureImporterCompression.CompressedHQ;
        t.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture>(path);
    }
}
#endif
