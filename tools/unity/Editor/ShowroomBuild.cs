// Called by tools/unity.sh. Not part of the halls: it only lives in the test project.
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using ShowroomTour;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

public static class ShowroomBuild
{
    static readonly string[] Tour = { "GalleryHall", "KidsHall", "SneakersHall" };
    static string[] Scenes => EditorBuildSettings.scenes.Select(s => s.path).ToArray();
    static IEnumerable<string> Halls => Directory.GetFiles("Assets", "*_Data.json", SearchOption.AllDirectories)
        .Select(p => Path.GetFileName(p).Replace("_Data.json", "")).OrderBy(n => n);

    // ---------------------------------------------------------------- Project
    public static void Prepare()
    {
        Directory.CreateDirectory("Assets/Tools");
        var rp = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Tools/URP.asset");
        if (rp == null)
        {
            var renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
            renderer.postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>(
                "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
            AssetDatabase.CreateAsset(renderer, "Assets/Tools/Renderer.asset");
            rp = UniversalRenderPipelineAsset.Create(renderer);
            AssetDatabase.CreateAsset(rp, "Assets/Tools/URP.asset");
        }
        rp.supportsHDR = true;
        rp.msaaSampleCount = 4;
        GraphicsSettings.defaultRenderPipeline = rp;
        for (int i = 0; i < QualitySettings.names.Length; i++) { QualitySettings.SetQualityLevel(i); QualitySettings.renderPipeline = rp; }
        PlayerSettings.colorSpace = ColorSpace.Linear;
        PlayerSettings.companyName = "D5";
        PlayerSettings.productName = "D5 Showroom";
        AssetDatabase.SaveAssets();
        EditorApplication.Exit(0);
    }

    public static void Connect() { SetUp(); EditorApplication.Exit(0); }

    static void SetUp()
    {
        ShowroomTourSetup.Connect();
        foreach (string hall in Halls.Except(Tour))                 // new halls: their own scene until they get a door in the tour
        {
            Directory.CreateDirectory("Assets/Scenes");
            string path = "Assets/Scenes/" + hall + ".unity";
            var scene = File.Exists(path) ? EditorSceneManager.OpenScene(path) : EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects);
            EditorSceneManager.SaveScene(scene, path);
            ShowroomHallSetup.Setup(hall);
            EditorSceneManager.SaveOpenScenes();
        }
        foreach (string hall in Halls)
        {
            string file = AssetDatabase.FindAssets(hall + "_Light").Select(AssetDatabase.GUIDToAssetPath).First(p => p.EndsWith(".exr"));
            var light = AssetDatabase.LoadAssetAtPath<Texture2D>(file);
            bool right = light.graphicsFormat == UnityEngine.Experimental.Rendering.GraphicsFormat.E5B9G9R9_UFloatPack32;
            Debug.Log((right ? "FORMAT OK: " : "FORMAT WRONG, the hall will look washed out: ") + hall + " " + light.graphicsFormat + " " + light.width);
        }
    }

    // ---------------------------------------------------------------- Pictures
    [System.Serializable] class Data { public Shot[] shots; }
    [System.Serializable] class Shot { public string name; public float[] from, to; public float fov; }

    /// The cameras of hall.py, with the textures of the active build target and the live floor mirror.
    public static void Pictures()
    {
        Directory.CreateDirectory("Out/pictures");
        const BindingFlags hidden = BindingFlags.NonPublic | BindingFlags.Instance;
        foreach (string hall in Halls)
        {
            string scene = (Tour.Contains(hall) ? "Assets/ShowroomTour/Scenes/" : "Assets/Scenes/") + hall + ".unity";
            EditorSceneManager.OpenScene(scene);
            foreach (var d in Object.FindObjectsByType<TourDoor>(FindObjectsSortMode.None)) d.gameObject.SetActive(false);
            foreach (var c in Object.FindObjectsByType<Canvas>(FindObjectsSortMode.None)) c.enabled = false;
            var floor = Object.FindFirstObjectByType<TourFloorMirror>();
            Camera eye = floor != null ? floor.eye : Camera.main, mirror = null;
            System.Action<string> call = n => { if (floor != null) typeof(TourFloorMirror).GetMethod(n, hidden).Invoke(floor, null); };
            call("Awake"); call("OnEnable");
            if (floor != null) mirror = (Camera)typeof(TourFloorMirror).GetField("mirror", hidden).GetValue(floor);
            string file = AssetDatabase.FindAssets(hall + "_Data").Select(AssetDatabase.GUIDToAssetPath).First(p => p.EndsWith(".json"));
            foreach (Shot s in JsonUtility.FromJson<Data>(File.ReadAllText(file)).shots)
            {
                const int w = 1920, h = 1080;
                eye.transform.position = new Vector3(s.from[0], s.from[1], s.from[2]);
                eye.transform.LookAt(new Vector3(s.to[0], s.to[1], s.to[2]));
                eye.fieldOfView = s.fov;
                eye.aspect = (float)w / h;
                var target = new RenderTexture(w, h, 24, RenderTextureFormat.ARGBHalf, RenderTextureReadWrite.Linear) { antiAliasing = 4 };
                eye.targetTexture = target;
                call("LateUpdate");
                if (mirror != null) mirror.Render();
                eye.Render();
                RenderTexture.active = target;
                var raw = new Texture2D(w, h, TextureFormat.RGBAFloat, false, true);
                raw.ReadPixels(new Rect(0, 0, w, h), 0, 0);
                Color[] colours = raw.GetPixels();
                for (int i = 0; i < colours.Length; i++) { colours[i] = colours[i].gamma; colours[i].a = 1f; }
                var picture = new Texture2D(w, h, TextureFormat.RGB24, false);
                picture.SetPixels(colours);
                File.WriteAllBytes("Out/pictures/" + hall + "_" + s.name + ".png", picture.EncodeToPNG());
                eye.targetTexture = null;
                RenderTexture.active = null;
                target.Release();
            }
            call("OnDisable");
        }
        Debug.Log("PICTURES OK, target " + EditorUserBuildSettings.activeBuildTarget);
        EditorApplication.Exit(0);
    }

    // ---------------------------------------------------------------- Builds
    static void Build(BuildTarget target, string path)
    {
        BuildSummary s = BuildPipeline.BuildPlayer(Scenes, path, target, BuildOptions.None).summary;
        Debug.Log("BUILD_RESULT " + s.result + " errors=" + s.totalErrors + " size=" + s.totalSize);
        EditorApplication.Exit(s.result == BuildResult.Succeeded ? 0 : 1);
    }

    public static void Walk()
    {
        PlayerSettings.runInBackground = true;
        PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);
        PlayerSettings.SetScriptingDefineSymbols(NamedBuildTarget.Standalone, "TOUR_TEST");
        PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.StandaloneLinux64, false);
        PlayerSettings.SetGraphicsAPIs(BuildTarget.StandaloneLinux64, new[] { GraphicsDeviceType.Vulkan, GraphicsDeviceType.OpenGLCore });
        Build(BuildTarget.StandaloneLinux64, "Out/linux/tour");
    }

    public static void Apk()
    {
        PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.d5.showroom");
        PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
        PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
        EditorUserBuildSettings.androidBuildSubtarget = MobileTextureSubtarget.ASTC;
        Build(BuildTarget.Android, "Out/D5-Showroom.apk");
    }

#if UNITY_WEBGL
    public static void Web()
    {
        EditorUserBuildSettings.webGLBuildSubtarget = WebGLTextureSubtarget.ASTC;       // the format of phones; computers unpack it at the start
        SetUp();                                                                        // the light needs its format for this target too
        PlayerSettings.SplashScreen.show = false;
        PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Disabled;       // tools/web/pack.py packs, the page unpacks
        PlayerSettings.WebGL.dataCaching = false;
        PlayerSettings.WebGL.nameFilesAsHashes = false;
        PlayerSettings.WebGL.initialMemorySize = 128;
        PlayerSettings.WebGL.powerPreference = WebGLPowerPreference.HighPerformance;
        PlayerSettings.SetIl2CppCodeGeneration(NamedBuildTarget.WebGL, Il2CppCodeGeneration.OptimizeSize);
        PlayerSettings.SetManagedStrippingLevel(NamedBuildTarget.WebGL, ManagedStrippingLevel.Medium);
        UnityEditor.WebGL.UserBuildSettings.codeOptimization = UnityEditor.WebGL.WasmCodeOptimization.DiskSize;
        Build(BuildTarget.WebGL, "Out/web");
    }
#endif
}
