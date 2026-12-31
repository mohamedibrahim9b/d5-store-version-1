// ShowroomHallSetup.cs  -  must stay in an "Editor" folder. Shared by every showroom hall.
// Each hall adds its own menu entries (<Id>Menu.cs) and its own numbers (Light/<Id>_Data.json):
//       Showroom > Setup <hall>              builds the hall in the open scene and saves it
//       Showroom > Take <hall> Screenshots   saves the review pictures to <project>/Screenshots/<Id>
// Needs Unity 2022.3 LTS or newer with URP. The light is already baked in Blender: do not press Generate Lighting.
#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

public static class ShowroomHallSetup
{
    const string HallShader = "Showroom/Baked Hall", SignShader = "Showroom/Sign", GlassShader = "Showroom/Glass";
    const float BloomThreshold = 1.0f, BloomIntensity = 0.20f;
    const float UnityExposure = -0.2f, Contrast = 5f;                  // on top of the hall's own exposure; same values in preview.py
    const float SignBrightness = 1.6f;
    static readonly Vector2 SignSize = new Vector2(3.10f, 0.62f);      // metres, when the hall does not set its own
    static readonly Color WallTone = new Color(0.66f, 0.55f, 0.42f);

    class MatDef
    {
        public string Name, Albedo, Normal;
        public Color Color = Color.white, Emission = Color.black;
        public float Tile = 1f, Metallic, Roughness, Reflectance = 0.04f;
        public float Bump = 0.6f, LocalLight, Polish;   // LocalLight: how much metal follows the baked light around it. Polish: brushed look
        public bool Floor, TwoSided, Glass;
    }

    // Tile = metres covered by one texture repeat. Emission is multiplied by the hall's ledGlow.
    // Gold has no normal map: its bumps are smaller than one step of an 8 bit picture, so they came out as hard flecks that sparkle.
    static readonly MatDef[] Materials =
    {
        new MatDef { Name = "Mat_Marble_Floor", Albedo = "T_Marble_Floor_Albedo", Tile = 3.2f, Roughness = 0.08f, Reflectance = 0.07f, Floor = true },
        new MatDef { Name = "Mat_Marble_Dark", Albedo = "T_Marble_Dark_Albedo", Tile = 1.6f, Roughness = 0.08f, Reflectance = 0.07f, Floor = true },
        new MatDef { Name = "Mat_Marble_Wall", Albedo = "T_Marble_Wall_Albedo", Tile = 3.0f, Roughness = 0.24f },
        new MatDef { Name = "Mat_Marble_Light", Albedo = "T_Marble_Light_Albedo", Tile = 3.0f, Roughness = 0.20f },
        new MatDef { Name = "Mat_Gold_Brass", Albedo = "T_Gold_Polish_Albedo", Color = new Color(1f, 0.99f, 0.95f), Tile = 0.8f, Metallic = 0.95f, Roughness = 0.17f,
                     LocalLight = 0.7f, Polish = 0.5f },
        new MatDef { Name = "Mat_Gold_Antique", Color = new Color(0.619f, 0.485f, 0.298f), Metallic = 0.95f, Roughness = 0.30f, LocalLight = 0.7f },
        new MatDef { Name = "Mat_Sign_Panel", Color = new Color(0.290f, 0.204f, 0.149f), Roughness = 0.70f },   // matte warm brown #4A3426
        new MatDef { Name = "Mat_Ceiling_Plaster", Color = new Color(0.969f, 0.954f, 0.935f), Roughness = 0.85f },
        new MatDef { Name = "Mat_LED_Warm", Color = Color.black, Emission = new Color(1f, 0.90f, 0.74f), Roughness = 0.5f },
        new MatDef { Name = "Mat_Plants", Albedo = "T_Plants_Albedo", Color = new Color(1.06f, 1.06f, 1.06f), Roughness = 0.55f, TwoSided = true },
        new MatDef { Name = "Mat_Cream_Lacquer", Color = new Color(0.945f, 0.924f, 0.886f), Roughness = 0.22f },
        new MatDef { Name = "Mat_Fabric_Cream", Color = new Color(0.876f, 0.832f, 0.767f), Roughness = 0.85f },
        new MatDef { Name = "Mat_Mirror", Color = new Color(0.955f, 0.955f, 0.945f), Metallic = 1f, Roughness = 0.04f },
        new MatDef { Name = "Mat_Light_Panel", Color = new Color(1.000f, 0.959f, 0.896f), Emission = new Color(0.62f, 0.56f, 0.47f), Roughness = 0.5f },
        new MatDef { Name = "Mat_Glass_Clear", Color = new Color(0.91f, 0.90f, 0.85f, 0.10f), Glass = true },
        new MatDef { Name = "Mat_Pastel_Sky", Color = new Color(0.680f, 0.804f, 0.865f), Roughness = 0.30f },
        new MatDef { Name = "Mat_Pastel_Blush", Color = new Color(0.906f, 0.715f, 0.680f), Roughness = 0.30f },
        new MatDef { Name = "Mat_Pastel_Mint", Color = new Color(0.708f, 0.832f, 0.735f), Roughness = 0.30f },
        new MatDef { Name = "Mat_Pastel_Butter", Color = new Color(0.931f, 0.821f, 0.584f), Roughness = 0.30f },
        new MatDef { Name = "Mat_Sport_Coral", Color = new Color(0.896f, 0.485f, 0.332f), Roughness = 0.32f },
        new MatDef { Name = "Mat_Sport_Navy", Color = new Color(0.206f, 0.304f, 0.450f), Roughness = 0.32f },
        new MatDef { Name = "Mat_Sport_Volt", Color = new Color(0.767f, 0.844f, 0.349f), Roughness = 0.32f },
    };

    // Written by the Blender export. Positions are Unity metres.
    [System.Serializable]
    class HallData
    {
        public string id, title;
        public int triangles;
        public float[] sky, equator, ground, probe, roomMin, roomMax, lowCeiling;
        public float roundRadius, roundCeiling, exposure, ledGlow;
        public float[] signSize, filter;
        public SignData[] signs;
        public ShotData[] shots;
    }
    [System.Serializable] class SignData { public string name; public float[] outward; }
    [System.Serializable] class ShotData { public string name; public float[] from, to; public float fov; }

    static string title = "Showroom", home = "Assets", generated = "Assets/Generated";       // the hall being set up

    // ---------------------------------------------------------------- Setup
    public static void Setup(string id)
    {
        HallData data = Load(id);
        if (data == null) return;
        if (EditorApplication.isPlayingOrWillChangePlaymode) { Fail("Exit Play Mode first."); return; }
        var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
        if (urp == null) { Fail("URP is not active. Assign a URP asset in Project Settings > Graphics and Quality."); return; }

        string modelPath = home + "/" + id + ".fbx", lightPath = home + "/Light/" + id + "_Light.exr",
               cubePath = home + "/Light/" + id + "_Reflection.exr";
        if (!File.Exists(modelPath) || !File.Exists(lightPath) || !File.Exists(cubePath))
        { Fail("Files are missing. Copy both folders inside Assets from the ZIP again."); return; }
        Shader hallShader = Shader.Find(HallShader), signShader = Shader.Find(SignShader), glassShader = Shader.Find(GlassShader);
        if (new[] { hallShader, signShader, glassShader }.Any(s => s == null || ShaderUtil.ShaderHasError(s)))
        { Fail("The Showroom shaders are missing or did not compile. Check the first red line in the Console."); return; }

        if (!AssetDatabase.IsValidFolder(generated)) AssetDatabase.CreateFolder(home, "Generated");
        PlayerSettings.colorSpace = ColorSpace.Linear;
        urp.supportsHDR = true;
        urp.msaaSampleCount = 4;
        EditorUtility.SetDirty(urp);

        Texture2D light = ImportTexture(lightPath, TextureImporterType.Default, false, TextureWrapMode.Clamp, true);
        Cubemap cube = ImportCube(cubePath);
        if (cube == null) { Fail("The reflection file was not imported as a cubemap."); return; }

        // Materials first, then the model picks them up by name.
        var mats = Materials.ToDictionary(d => d.Name, d => BuildMaterial(d, d.Glass ? glassShader : hallShader, light, cube, data));
        ConfigureModel(modelPath, mats);

        string undo = "Setup " + title, rigName = id + "_Rig";
        Scene scene = SceneManager.GetActiveScene();
        var model = AssetDatabase.LoadAssetAtPath<GameObject>(modelPath);
        GameObject hall = scene.GetRootGameObjects().FirstOrDefault(g => PrefabUtility.GetCorrespondingObjectFromSource(g) == model);
        if (hall == null)
        {
            hall = (GameObject)PrefabUtility.InstantiatePrefab(model);
            Undo.RegisterCreatedObjectUndo(hall, undo);
        }
        hall.transform.position = Vector3.zero;              // the baked reflections expect the hall at the origin

        GameObject old = scene.GetRootGameObjects().FirstOrDefault(g => g.name == rigName);
        if (old != null) Undo.DestroyObjectImmediate(old);
        var rig = new GameObject(rigName);
        Undo.RegisterCreatedObjectUndo(rig, undo);

        MeshRenderer[] all = hall.GetComponentsInChildren<MeshRenderer>(true);
        Bounds bounds = all[0].bounds;
        foreach (MeshRenderer r in all)
        {
            bounds.Encapsulate(r.bounds);
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
        }
        AddProductLighting(rig.transform, scene, bounds, cube, data);
        AddVolume(rig.transform, id, data);
        int signs = AddSigns(rig.transform, hall, signShader, data);

        AssetDatabase.SaveAssets();
        EditorSceneManager.MarkSceneDirty(scene);
        string scenePath = string.IsNullOrEmpty(scene.path) ? generated + "/" + id + ".unity" : scene.path;
        bool saved = EditorSceneManager.SaveScene(scene, scenePath);
        Selection.activeGameObject = hall;

        int wrong = all.Sum(r => r.sharedMaterials.Count(m => m == null || (m.shader != hallShader && m.shader != glassShader)));
        long tris = all.Sum(r => (long)r.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3);
        string report = "parts=" + all.Length + ", triangles=" + tris + " (expected " + data.triangles + "), wrong materials=" +
                        wrong + ", signs=" + signs + "/" + data.signs.Length + ", baked light=" + (light != null) + ", scene saved=" + saved;
        if (wrong == 0 && signs == data.signs.Length && light != null && saved && System.Math.Abs(tris - data.triangles) < data.triangles / 50)
            Debug.Log("[" + title + "] SETUP OK: " + report, hall);
        else
            Debug.LogError("[" + title + "] SETUP FAILED: " + report, hall);
    }

    // Finds the hall by its data file, so its folder can sit anywhere inside Assets.
    static HallData Load(string id)
    {
        title = id;
        string path = Find(id + "_Data", ".json");
        if (path == null) { Fail(id + "_Data.json is missing. Copy the hall folder from the ZIP again."); return null; }
        home = path.Substring(0, path.LastIndexOf("/Light/", System.StringComparison.Ordinal));
        generated = home + "/Generated";
        var data = JsonUtility.FromJson<HallData>(File.ReadAllText(path));
        title = data.title;
        return data;
    }

    // ---------------------------------------------------------------- Assets
    static Material BuildMaterial(MatDef d, Shader shader, Texture2D light, Cubemap cube, HallData data)
    {
        Material m = LoadOrCreate(generated + "/" + d.Name + ".mat", shader);
        if (d.Glass)
        {
            m.SetColor("_BaseColor", d.Color);
            m.SetTexture("_ReflectionCube", cube);
            m.SetVector("_ProbePosition", new Vector4(data.probe[0], data.probe[1], data.probe[2], 0f));
            m.SetVector("_RoomMin", new Vector4(data.roomMin[0], data.roomMin[1], data.roomMin[2], 0f));
            m.SetVector("_RoomMax", new Vector4(data.roomMax[0], data.roomMax[1], data.roomMax[2], 0f));
            EditorUtility.SetDirty(m);
            return m;
        }
        m.SetTexture("_BaseMap", d.Albedo == null ? null : ImportNamed(d.Albedo, TextureImporterType.Default, true));
        m.SetTextureScale("_BaseMap", Vector2.one / d.Tile);
        m.SetColor("_BaseColor", d.Color);
        m.SetTexture("_BumpMap", d.Normal == null ? null : ImportNamed(d.Normal, TextureImporterType.NormalMap, false));
        m.SetFloat("_BumpScale", d.Normal == null ? 0f : d.Bump);
        m.SetFloat("_Metallic", d.Metallic);
        m.SetFloat("_Roughness", d.Roughness);
        m.SetFloat("_Reflectance", d.Reflectance);
        m.SetColor("_EmissionColor", d.Emission * data.ledGlow);
        m.SetTexture("_LightMap", light);
        m.SetTexture("_ReflectionCube", cube);
        m.SetFloat("_ReflectionMips", 6f);
        m.SetFloat("_LocalLight", d.LocalLight);
        m.SetFloat("_AverageLight", 1.1f * (0.3f * data.equator[0] + 0.6f * data.equator[1] + 0.1f * data.equator[2]));
        m.SetFloat("_Mirror", d.Floor || d.Name == "Mat_Gold_Brass" ? 1f : 0f);         // brass lines lie in the floor
        m.SetFloat("_Polish", d.Polish);
        m.SetVector("_ProbePosition", new Vector4(data.probe[0], data.probe[1], data.probe[2], 0f));
        m.SetVector("_RoomMin", new Vector4(data.roomMin[0], data.roomMin[1], data.roomMin[2], 0f));
        m.SetVector("_RoomMax", new Vector4(data.roomMax[0], data.roomMax[1], data.roomMax[2], 0f));
        m.SetVector("_LowCeiling", data.lowCeiling != null && data.lowCeiling.Length == 3 ? (Vector4)ToVector(data.lowCeiling) : Vector4.zero);
        m.SetVector("_RoundRoom", d.Floor ? new Vector4(data.roundRadius, data.roundCeiling, 0f, 0f) : Vector4.zero);
        m.SetFloat("_Cull", d.TwoSided ? 0f : 2f);
        EditorUtility.SetDirty(m);
        return m;
    }

    static Material LoadOrCreate(string path, Shader shader)
    {
        var m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null) { m = new Material(shader); AssetDatabase.CreateAsset(m, path); }
        m.shader = shader;
        return m;
    }

    static void ConfigureModel(string path, Dictionary<string, Material> mats)
    {
        var importer = (ModelImporter)AssetImporter.GetAtPath(path);
        importer.useFileScale = true;
        importer.globalScale = 1f;
        importer.importCameras = false;
        importer.importLights = false;
        importer.importAnimation = false;
        importer.animationType = ModelImporterAnimationType.None;
        importer.importNormals = ModelImporterNormals.Import;
        importer.generateSecondaryUV = false;                // UV2 comes from Blender and matches the baked light
        importer.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
        foreach (KeyValuePair<string, Material> m in mats)
            importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), m.Key), m.Value);
        importer.SaveAndReimport();
    }

    static Texture2D ImportNamed(string name, TextureImporterType type, bool srgb)
    {
        string path = Find(name, ".png");
        if (path == null) { Debug.LogError("[" + title + "] Missing texture: " + name + ".png"); return null; }
        return ImportTexture(path, type, srgb, TextureWrapMode.Repeat);
    }

    static Texture2D ImportTexture(string path, TextureImporterType type, bool srgb, TextureWrapMode wrap, bool light = false)
    {
        var t = (TextureImporter)AssetImporter.GetAtPath(path);
        t.textureType = type;
        t.sRGBTexture = srgb;
        t.wrapMode = wrap;
        t.mipmapEnabled = true;
        t.maxTextureSize = 2048;
        t.anisoLevel = light ? 1 : 4;                        // signs too: they are mostly seen from the side
        t.npotScale = TextureImporterNPOTScale.None;
        // On phones the automatic format is ASTC without HDR. It moves the strength of the light to the alpha channel,
        // which the hall shader does not read, so every shadow is lost. RGB9E5 keeps the light and runs on every phone.
        // Computers use it too, so the pictures taken there match the phone.
        if (light)
            foreach (string platform in new[] { "Android", "iPhone", "Standalone", "WebGL" })
                t.SetPlatformTextureSettings(new TextureImporterPlatformSettings
                    { name = platform, overridden = true, maxTextureSize = 2048, format = TextureImporterFormat.RGB9E5 });
        t.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }

    static Cubemap ImportCube(string path)
    {
        var t = (TextureImporter)AssetImporter.GetAtPath(path);
        var s = new TextureImporterSettings();
        t.ReadTextureSettings(s);
        s.textureShape = TextureImporterShape.TextureCube;
        s.generateCubemap = TextureImporterGenerateCubemap.AutoCubemap;      // six faces side by side
        s.cubemapConvolution = TextureImporterCubemapConvolution.Specular;   // blur levels for rough surfaces
        s.mipmapEnabled = true;
        t.SetTextureSettings(s);
        t.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Cubemap>(path);
    }

    static string Find(string name, string extension)
    {
        return AssetDatabase.FindAssets(name).Select(AssetDatabase.GUIDToAssetPath)
            .FirstOrDefault(p => Path.GetFileName(p) == name + extension);
    }

    // ---------------------------------------------------------------- Scene
    // The hall ignores all of this. It is only for objects you add later (people, products, furniture).
    static void AddProductLighting(Transform rig, Scene scene, Bounds bounds, Cubemap cube, HallData data)
    {
        RenderSettings.skybox = null;
        RenderSettings.ambientMode = AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = ToColor(data.sky);
        RenderSettings.ambientEquatorColor = ToColor(data.equator);
        RenderSettings.ambientGroundColor = ToColor(data.ground);
        foreach (Light l in scene.GetRootGameObjects().SelectMany(g => g.GetComponentsInChildren<Light>()))
            if (l.type == LightType.Directional && l.enabled) { Undo.RecordObject(l, "Setup " + title); l.enabled = false; }

        var probe = NewChild(rig, "Reflection Probe").AddComponent<ReflectionProbe>();
        probe.transform.position = ToVector(data.probe);
        probe.mode = ReflectionProbeMode.Custom;
        probe.customBakedTexture = cube;
        probe.boxProjection = true;
        probe.center = bounds.center - probe.transform.position;
        probe.size = bounds.size;
    }

    static Color ToColor(float[] linear) { return new Color(linear[0], linear[1], linear[2]).gamma; }

    static Vector3 ToVector(float[] v) { return new Vector3(v[0], v[1], v[2]); }

    static void AddVolume(Transform rig, string id, HallData data)
    {
        string path = generated + "/" + id + "_PostProcess.asset";
        var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
        if (profile == null) { profile = ScriptableObject.CreateInstance<VolumeProfile>(); AssetDatabase.CreateAsset(profile, path); }
        GetOverride<Tonemapping>(profile).mode.Override(TonemappingMode.ACES);
        Bloom bloom = GetOverride<Bloom>(profile);
        bloom.threshold.Override(BloomThreshold);
        bloom.intensity.Override(BloomIntensity);
        GetOverride<ColorAdjustments>(profile).postExposure.Override(data.exposure + UnityExposure);
        GetOverride<ColorAdjustments>(profile).contrast.Override(Contrast);
        GetOverride<ColorAdjustments>(profile).colorFilter.Override(data.filter != null && data.filter.Length == 3 ? new Color(data.filter[0], data.filter[1], data.filter[2]) : Color.white);
        foreach (VolumeComponent c in profile.components) EditorUtility.SetDirty(c);
        EditorUtility.SetDirty(profile);
        var volume = NewChild(rig, "Global Volume").AddComponent<Volume>();
        volume.isGlobal = true;
        volume.priority = 1f;
        volume.sharedProfile = profile;

        Camera cam = Camera.main;
        if (cam == null) return;
        Undo.RecordObject(cam, "Setup " + title);
        cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = WallTone;
        cam.nearClipPlane = 0.05f;
        Vector3 p = cam.transform.position, lo = ToVector(data.roomMin), hi = ToVector(data.roomMax);
        bool inside = p.x > lo.x + 0.5f && p.x < hi.x - 0.5f && p.z > lo.z + 0.5f && p.z < hi.z - 0.5f &&
                      p.y > lo.y + 0.3f && p.y < hi.y - 0.5f;
        if (data.roundRadius > 0f) inside &= new Vector2(p.x, p.z).magnitude < data.roundRadius - 0.5f;
        if (inside || data.shots.Length == 0) return;
        Undo.RecordObject(cam.transform, "Setup " + title);          // the camera was outside the hall
        Vector3 from = ToVector(data.shots[0].from);
        cam.transform.position = from;
        cam.transform.rotation = Quaternion.LookRotation(ToVector(data.shots[0].to) - from, Vector3.up);
        cam.fieldOfView = data.shots[0].fov;
    }

    static T GetOverride<T>(VolumeProfile profile) where T : VolumeComponent
    {
        if (profile.TryGet(out T component)) return component;
        component = profile.Add<T>();
        component.name = typeof(T).Name;
        component.hideFlags = HideFlags.HideInInspector | HideFlags.HideInHierarchy;
        AssetDatabase.AddObjectToAsset(component, profile);
        return component;
    }

    // Each sign is a picture: replace _BaseMap on its material at runtime to change the name.
    static int AddSigns(Transform rig, GameObject hall, Shader shader, HallData data)
    {
        if (data.signs.Length == 0) return 0;
        int count = 0;
        Transform group = NewChild(rig, "Signs").transform;
        foreach (SignData sign in data.signs)
        {
            Transform anchor = hall.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Anchor_Sign_" + sign.name);
            string path = home + "/Signs/Sign_" + sign.name + ".png";
            if (anchor == null || !File.Exists(path)) continue;
            Material m = LoadOrCreate(generated + "/Mat_Sign_" + sign.name + ".mat", shader);
            m.SetTexture("_BaseMap", ImportTexture(path, TextureImporterType.Default, true, TextureWrapMode.Clamp));
            m.SetFloat("_Intensity", SignBrightness);
            EditorUtility.SetDirty(m);

            GameObject quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
            quad.name = "Sign_" + sign.name;
            Object.DestroyImmediate(quad.GetComponent<Collider>());
            quad.transform.SetParent(group, false);
            Vector3 outward = ToVector(sign.outward).normalized;
            quad.transform.position = anchor.position + outward * 0.040f + Vector3.up * 0.012f;
            quad.transform.rotation = Quaternion.LookRotation(outward, Vector3.up);
            bool own = data.signSize != null && data.signSize.Length == 2;
            quad.transform.localScale = new Vector3(own ? data.signSize[0] : SignSize.x, own ? data.signSize[1] : SignSize.y, 1f);
            var r = quad.GetComponent<MeshRenderer>();
            r.sharedMaterial = m;
            r.shadowCastingMode = ShadowCastingMode.Off;
            count++;
        }
        return count;
    }

    static GameObject NewChild(Transform parent, string name)
    {
        var go = new GameObject(name);
        go.transform.SetParent(parent, false);
        return go;
    }

    static void Fail(string message)
    {
        Debug.LogError("[" + title + "] SETUP FAILED: " + message);
        if (!Application.isBatchMode) EditorUtility.DisplayDialog(title, message, "OK");
    }

    // ---------------------------------------------------------------- Review pictures (same angles as the previews)
    public static void Screenshots(string id)
    {
        HallData data = Load(id);
        if (data == null) return;
        string folder = Path.Combine(Path.Combine(Directory.GetParent(Application.dataPath).FullName, "Screenshots"), id);
        Directory.CreateDirectory(folder);
        var go = new GameObject("Showroom_TempCamera");
        var cam = go.AddComponent<Camera>();
        cam.nearClipPlane = 0.05f;
        cam.farClipPlane = 200f;
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = WallTone;
        cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        var target = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
        var picture = new Texture2D(1920, 1080, TextureFormat.RGB24, false);
        cam.targetTexture = target;
        foreach (ShotData s in data.shots)
        {
            Vector3 from = ToVector(s.from);
            go.transform.position = from;
            go.transform.rotation = Quaternion.LookRotation(ToVector(s.to) - from, Vector3.up);
            cam.fieldOfView = s.fov;
            cam.Render();
            RenderTexture.active = target;
            picture.ReadPixels(new Rect(0, 0, 1920, 1080), 0, 0);
            picture.Apply();
            File.WriteAllBytes(Path.Combine(folder, s.name + ".png"), picture.EncodeToPNG());
        }
        RenderTexture.active = null;
        cam.targetTexture = null;
        Object.DestroyImmediate(go);
        Object.DestroyImmediate(target);
        Object.DestroyImmediate(picture);
        Debug.Log("[" + title + "] Screenshots saved to " + folder);
    }
}
#endif
