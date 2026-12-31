// ShowroomPictureTable.cs  -  must stay in an "Editor" folder.
// Takes the look of a hall (its Global Volume: exposure, contrast, colour filter, ACES) and stores it in a small table that the
// Showroom shaders read. The table is measured, not calculated: the camera grades one strip with all brightnesses.
#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class ShowroomPictureTable
{
    const int Cells = 40;

    public static Texture3D Build(Volume volume, string path)
    {
        // the glow round lights is no colour: it stays out of the table
        volume.sharedProfile.TryGet(out Bloom bloom);
        bool glow = bloom != null && bloom.active;
        if (bloom != null) bloom.active = false;

        var go = new GameObject("Table Camera") { hideFlags = HideFlags.HideAndDontSave };
        go.transform.position = new Vector3(0f, -500f, 0f);
        var cam = go.AddComponent<Camera>();
        cam.orthographic = true;
        cam.orthographicSize = 0.5f;
        cam.nearClipPlane = 0.1f;
        cam.farClipPlane = 2f;
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.allowMSAA = false;
        cam.allowHDR = true;
        cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        GameObject strip = GameObject.CreatePrimitive(PrimitiveType.Quad);
        strip.hideFlags = HideFlags.HideAndDontSave;
        strip.transform.SetParent(go.transform, false);
        strip.transform.localPosition = Vector3.forward;
        strip.transform.localScale = new Vector3(Cells, 1f, 1f);
        var source = new Material(Shader.Find("Hidden/Showroom/Table Source"));
        source.SetFloat("_Cells", Cells);
        strip.GetComponent<MeshRenderer>().sharedMaterial = source;

        var target = new RenderTexture(Cells * Cells, Cells, 16, RenderTextureFormat.ARGBHalf, RenderTextureReadWrite.Linear);
        cam.targetTexture = target;
        cam.Render();
        RenderTexture.active = target;
        var read = new Texture2D(Cells * Cells, Cells, TextureFormat.RGBAFloat, false, true);
        read.ReadPixels(new Rect(0, 0, Cells * Cells, Cells), 0, 0);
        read.Apply();
        RenderTexture.active = null;
        Color[] flat = read.GetPixels(), cube = new Color[Cells * Cells * Cells];
        for (int b = 0; b < Cells; b++)
            for (int g = 0; g < Cells; g++)
                for (int r = 0; r < Cells; r++)
                {
                    Color c = flat[g * Cells * Cells + b * Cells + r];
                    c.a = 1f;
                    cube[(b * Cells + g) * Cells + r] = c;
                }
        var table = new Texture3D(Cells, Cells, Cells, TextureFormat.RGBAHalf, false) { name = "Picture", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
        table.SetPixels(cube);
        table.Apply(false, true);
        AssetDatabase.DeleteAsset(path);
        AssetDatabase.CreateAsset(table, path);

        if (bloom != null) bloom.active = glow;
        cam.targetTexture = null;
        Object.DestroyImmediate(go);
        Object.DestroyImmediate(source);
        Object.DestroyImmediate(read);
        target.Release();
        Color white = cube[cube.Length - 1], grey = cube[((Cells / 2) * Cells + Cells / 2) * Cells + Cells / 2];
        Debug.Log("[" + System.IO.Path.GetFileNameWithoutExtension(path) + "] TABLE " + (white.g > 0.9f && grey.g > 0.05f && grey.g < 0.9f ? "OK" : "WRONG") + ": middle " + grey + ", brightest " + white);
        return AssetDatabase.LoadAssetAtPath<Texture3D>(path);
    }
}
#endif
