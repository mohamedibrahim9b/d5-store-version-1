// ShowroomStandsSetup.cs  -  must stay in an "Editor" folder.
//       Showroom > Setup Stands      makes the URP materials and one prefab per stand in Assets/ShowroomStands/Prefabs
// Drag a prefab into any hall: pivot on the floor, front = blue arrow (+Z). Run it again after replacing a model.
// Needs Unity 2022.3 LTS or newer with URP. Stands are lit by the scene (ambient, reflection probe and your lights).
#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class ShowroomStandsSetup
{
    const int Expected = 12;

    class MatDef
    {
        public string Name, Albedo, Normal;
        public Color Linear = Color.white, Glow = Color.black;       // linear values
        public float Tile = 1f, Metallic, Smoothness = 0.5f;
        public bool Glass;
    }

    static readonly MatDef[] Materials =
    {
        new MatDef { Name = "Mat_Cream_Lacquer", Linear = new Color(0.880f, 0.835f, 0.760f), Smoothness = 0.78f },
        new MatDef { Name = "Mat_Marble_Light", Albedo = "T_Marble_Light_Albedo", Tile = 3.0f, Smoothness = 0.80f },
        new MatDef { Name = "Mat_Gold_Brass", Albedo = "T_Gold_Albedo", Normal = "T_Gold_Normal", Tile = 0.8f, Metallic = 0.95f, Smoothness = 0.80f },
        new MatDef { Name = "Mat_Fabric_Cream", Linear = new Color(0.74f, 0.66f, 0.55f), Smoothness = 0.12f },
        new MatDef { Name = "Mat_Mirror", Linear = new Color(0.90f, 0.90f, 0.88f), Metallic = 1f, Smoothness = 0.98f },
        new MatDef { Name = "Mat_LED_Warm", Linear = Color.black, Glow = new Color(1f, 0.80f, 0.54f) * 4.5f },
        new MatDef { Name = "Mat_Light_Panel", Linear = new Color(1f, 0.91f, 0.78f), Glow = new Color(1f, 0.90f, 0.74f) * 1.2f },
        new MatDef { Name = "Mat_Glass_Clear", Linear = new Color(0.86f, 0.95f, 0.91f), Smoothness = 0.97f, Glass = true },
    };

    [MenuItem("Showroom/Setup Stands")]
    public static void Setup()
    {
        if (!(GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset)) { Debug.LogError("[Stands] SETUP FAILED: URP is not active."); return; }
        string script = AssetDatabase.FindAssets("ShowroomStandsSetup").Select(AssetDatabase.GUIDToAssetPath).FirstOrDefault(p => p.EndsWith("ShowroomStandsSetup.cs"));
        string home = script == null ? "Assets/ShowroomStands" : Path.GetDirectoryName(Path.GetDirectoryName(script)).Replace('\\', '/');
        foreach (string folder in new[] { "Materials", "Prefabs" })
            if (!AssetDatabase.IsValidFolder(home + "/" + folder)) AssetDatabase.CreateFolder(home, folder);

        var mats = new Dictionary<string, Material>();
        foreach (MatDef d in Materials) mats[d.Name] = Build(d, home + "/Materials/" + d.Name + ".mat");

        int done = 0, wrong = 0;
        long triangles = 0;
        foreach (string path in Directory.GetFiles(home + "/Models", "Fix_*.fbx").Select(p => p.Replace('\\', '/')).OrderBy(p => p))
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            importer.importCameras = importer.importLights = importer.importAnimation = false;
            importer.animationType = ModelImporterAnimationType.None;
            importer.importNormals = ModelImporterNormals.Import;
            importer.generateSecondaryUV = false;                    // UV2 comes from Blender
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            foreach (KeyValuePair<string, Material> m in mats)
                importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), m.Key), m.Value);
            importer.SaveAndReimport();

            var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path));
            foreach (MeshRenderer r in go.GetComponentsInChildren<MeshRenderer>())
            {
                Mesh mesh = r.GetComponent<MeshFilter>().sharedMesh;
                triangles += mesh.triangles.Length / 3;
                wrong += r.sharedMaterials.Count(m => m == null || !mats.ContainsValue(m));
                r.gameObject.AddComponent<MeshCollider>().sharedMesh = mesh;   // lets you place products on the shelves with a raycast
            }
            PrefabUtility.SaveAsPrefabAsset(go, home + "/Prefabs/" + Path.GetFileNameWithoutExtension(path) + ".prefab");
            Object.DestroyImmediate(go);
            done++;
        }
        AssetDatabase.SaveAssets();
        string report = done + "/" + Expected + " stands, " + triangles + " triangles, wrong materials=" + wrong;
        if (done == Expected && wrong == 0) Debug.Log("[Stands] SETUP OK: " + report);
        else Debug.LogError("[Stands] SETUP FAILED: " + report);
    }

    static Material Build(MatDef d, string path)
    {
        Shader lit = Shader.Find("Universal Render Pipeline/Lit");
        var m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null) { m = new Material(lit); AssetDatabase.CreateAsset(m, path); }
        m.shader = lit;
        Color c = d.Linear.gamma;
        c.a = d.Glass ? 0.16f : 1f;
        m.SetColor("_BaseColor", c);
        m.SetTexture("_BaseMap", d.Albedo == null ? null : Import(d.Albedo, false));
        m.SetTextureScale("_BaseMap", Vector2.one / d.Tile);          // UV1 is in metres, same density as the halls
        m.SetFloat("_Metallic", d.Metallic);
        m.SetFloat("_Smoothness", d.Smoothness);
        if (d.Normal != null) { m.SetTexture("_BumpMap", Import(d.Normal, true)); m.SetFloat("_BumpScale", 0.6f); m.EnableKeyword("_NORMALMAP"); }
        if (d.Glow.maxColorComponent > 0f)
        {
            m.EnableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", d.Glow);
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
        }
        if (d.Glass)
        {
            m.SetFloat("_Surface", 1f);
            m.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
            m.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_ZWrite", 0f);
            m.SetOverrideTag("RenderType", "Transparent");
            m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            m.renderQueue = (int)RenderQueue.Transparent;
        }
        m.enableInstancing = true;
        EditorUtility.SetDirty(m);
        return m;
    }

    static Texture2D Import(string name, bool normal)
    {
        string path = AssetDatabase.FindAssets(name).Select(AssetDatabase.GUIDToAssetPath).FirstOrDefault(p => Path.GetFileName(p) == name + ".png");
        if (path == null) { Debug.LogError("[Stands] Missing texture: " + name + ".png"); return null; }
        var t = (TextureImporter)AssetImporter.GetAtPath(path);
        TextureImporterType type = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
        if (t.textureType != type) { t.textureType = type; t.sRGBTexture = !normal; t.SaveAndReimport(); }
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }
}
#endif
