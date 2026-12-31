// ShowroomTourSetup.cs  -  must stay in an "Editor" folder.
//       Showroom > Connect The Three Halls
// Runs the setup of each hall in a scene of its own (the baked reflections need every hall at the origin), joins its parts by
// material (ShowroomHallMerge), adds the visitor,
// the round stick and the pressable doors, and puts the scenes in Build Settings with the gallery first. Safe to run again.
#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ShowroomTour;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

public static class ShowroomTourSetup
{
    const string RigName = "ShowroomTour_Rig", Gallery = "GalleryHall", Kids = "KidsHall", Sneakers = "SneakersHall";
    const float HoloSize = 0.60f, LabelWidth = 0.31f, LabelAspect = 2.5f;      // metres; the glass itself is 0.44 across

    // Metres, in the space of the hall. Foot = middle of the opening on the wall face, Out = into the hall.
    class DoorDef
    {
        public string Hall, Target, Label, Leaves;
        public Vector3 Foot, Out;
        public float HalfWidth, Height, HoloY, SpawnTurn;
    }

    static readonly DoorDef[] Doors =
    {
        new DoorDef { Hall = Gallery, Target = Sneakers, Label = "Label_Enter", Leaves = "Door_01_", Foot = new Vector3(-5.5f, 0f, -8.25f), Out = Vector3.right,
                      HalfWidth = 2.1f, Height = 2.95f, HoloY = 1.45f, SpawnTurn = -50f },
        new DoorDef { Hall = Gallery, Target = Kids, Label = "Label_Enter", Leaves = "Door_04_", Foot = new Vector3(5.5f, 0f, 1.05f), Out = Vector3.left,
                      HalfWidth = 2.1f, Height = 2.95f, HoloY = 1.45f, SpawnTurn = -50f },
        new DoorDef { Hall = Kids, Target = Gallery, Label = "Label_Back", Foot = new Vector3(0f, 0f, -4.586f), Out = Vector3.forward,
                      HalfWidth = 0.95f, Height = 2.27f, HoloY = 0.98f },
        new DoorDef { Hall = Sneakers, Target = Gallery, Label = "Label_Back", Foot = new Vector3(0f, 0f, -7.281f), Out = Vector3.forward,
                      HalfWidth = 1.05f, Height = 2.55f, HoloY = 1.40f },
    };

    // Where the visitor stands when a hall opens. The gallery is the first scene.
    static readonly Dictionary<string, Vector3> Starts = new Dictionary<string, Vector3>
    {
        { Gallery, new Vector3(0f, 0f, -14.6f) }, { Kids, new Vector3(0f, 0f, -3.3f) }, { Sneakers, new Vector3(0f, 0f, -5.9f) },
    };

    static string home;

    [MenuItem("Showroom/Connect The Three Halls")]
    public static void Connect()
    {
        if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
        string self = AssetDatabase.FindAssets("ShowroomTourSetup t:MonoScript").Select(AssetDatabase.GUIDToAssetPath).First();
        home = Path.GetDirectoryName(Path.GetDirectoryName(self)).Replace('\\', '/');
        Folder(home, "Scenes");
        Folder(home, "Generated");

        var paths = new List<string>();
        int doors = 0;
        foreach (string hall in new[] { Gallery, Kids, Sneakers })
        {
            string path = home + "/Scenes/" + hall + ".unity";
            Scene scene = File.Exists(path) ? EditorSceneManager.OpenScene(path) : EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects);
            foreach (GameObject g in scene.GetRootGameObjects().Where(g => g.name == RigName)) Object.DestroyImmediate(g);
            if (Camera.main == null)
                new GameObject("Main Camera", typeof(Camera), typeof(AudioListener)).tag = "MainCamera";
            EditorSceneManager.SaveScene(scene, path);
            ShowroomHallSetup.Setup(hall);

            GameObject model = scene.GetRootGameObjects().FirstOrDefault(g => g.name == hall);
            if (model == null) { Debug.LogError("[Showroom Tour] SETUP FAILED: " + hall + " was not built. See the message above."); return; }

            var rig = new GameObject(RigName);
            string[] moving = Doors.Where(d => d.Hall == hall && d.Leaves != null).Select(d => d.Leaves).ToArray();
            if (ShowroomHallMerge.Merge(model, rig.transform, home + "/Generated/" + hall + "_Merged.asset",
                                        r => moving.Any(r.name.StartsWith)) == null) return;
            foreach (MeshFilter f in model.GetComponentsInChildren<MeshFilter>().Concat(rig.GetComponentsInChildren<MeshFilter>()))
                if (!f.TryGetComponent(out MeshCollider _)) f.gameObject.AddComponent<MeshCollider>().sharedMesh = f.sharedMesh;

            TourPlayer player = AddPlayer(rig.transform, Starts[hall]);
            AddControls(rig.transform, player);
            AddFloorMirror(rig.transform, model, player.eye, home + "/Generated/" + hall);
            AddPicture(rig, hall, player.eye);
            ShowroomFarSigns.Build(model, rig.transform, player.eye.transform.position, home + "/Generated/" + hall);
            foreach (DoorDef d in Doors.Where(d => d.Hall == hall))
                doors += AddDoor(rig.transform, model, d) ? 1 : 0;
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene, path);
            paths.Add(path);
        }

        EditorBuildSettings.scenes = paths.Select(p => new EditorBuildSettingsScene(p, true))
            .Concat(EditorBuildSettings.scenes.Where(s => !paths.Contains(s.path))).ToArray();
        UseWorkingRenderPath();
        AssetDatabase.SaveAssets();
        EditorSceneManager.OpenScene(paths[0]);
        if (doors == Doors.Length) Debug.Log("[Showroom Tour] TOUR OK: scenes=" + paths.Count + ", doors=" + doors + "/" + Doors.Length);
        else Debug.LogError("[Showroom Tour] SETUP FAILED: doors=" + doors + "/" + Doors.Length);
    }

    // The halls use 4x MSAA. In Unity 6000.0 (seen in 6000.0.23f1, URP 17.0.3) a build then shows a black screen with
    // "Attempting to resolve render surface with no resolve target specified". The compatibility path draws it correctly.
    static void UseWorkingRenderPath()
    {
#if UNITY_6000_0
        var path = GraphicsSettings.GetRenderPipelineSettings<RenderGraphSettings>();
        if (path == null || path.enableRenderCompatibilityMode) return;
        path.enableRenderCompatibilityMode = true;
        EditorUtility.SetDirty(GraphicsSettings.GetSettingsForRenderPipeline<UniversalRenderPipeline>());
        Debug.Log("[Showroom Tour] Turned on Project Settings > Graphics > Render Graph > Compatibility Mode (needed for MSAA in this Unity version).");
#endif
    }

    // ---------------------------------------------------------------- Visitor
    static TourPlayer AddPlayer(Transform rig, Vector3 start)
    {
        GameObject go = Child(rig, "Visitor");
        go.transform.position = start;
        var body = go.AddComponent<CharacterController>();
        body.height = 1.75f;
        body.radius = 0.28f;
        body.center = new Vector3(0f, 0.92f, 0f);
        body.stepOffset = 0.3f;
        body.slopeLimit = 50f;
        var player = go.AddComponent<TourPlayer>();
        Camera eye = Camera.main;
        eye.transform.SetParent(go.transform, false);
        eye.transform.localPosition = new Vector3(0f, TourPlayer.EyeHeight, 0f);
        eye.transform.localRotation = Quaternion.identity;
        eye.fieldOfView = 60f;
        eye.farClipPlane = 60f;
        player.eye = eye;
        return player;
    }

    static void AddControls(Transform rig, TourPlayer player)
    {
        var events = Child(rig, "Event System").AddComponent<EventSystem>();
#if ENABLE_INPUT_SYSTEM && !ENABLE_LEGACY_INPUT_MANAGER
        events.gameObject.AddComponent<UnityEngine.InputSystem.UI.InputSystemUIInputModule>();
#else
        events.gameObject.AddComponent<StandaloneInputModule>();
#endif
        GameObject go = Child(rig, "Controls");
        go.layer = LayerMask.NameToLayer("UI");
        var canvas = go.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        var scaler = go.AddComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1080f, 1080f);          // same size on tall and wide screens
        scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;
        go.AddComponent<GraphicRaycaster>();

        RectTransform look = Rect(go.transform, "Look Area");
        Stretch(look);
        look.gameObject.AddComponent<Image>().color = Color.clear;
        look.GetComponent<CanvasRenderer>().cullTransparentMesh = true;  // catches fingers, draws nothing
        look.gameObject.AddComponent<TourLookArea>().player = player;

        RectTransform safe = Rect(go.transform, "Safe Area");
        Stretch(safe);
        safe.gameObject.AddComponent<TourSafeArea>();
        Rect(safe, "Numbers").gameObject.AddComponent<TourHud>();        // temporary test numbers, top left
        RectTransform ring = Rect(safe, "Stick");
        ring.anchorMin = ring.anchorMax = ring.pivot = Vector2.zero;
        ring.anchoredPosition = new Vector2(76f, 104f);                  // clear of the edges, where a finger moves the window of the phone
        ring.sizeDelta = new Vector2(212f, 212f);
        var disc = ring.gameObject.AddComponent<Image>();
        disc.sprite = Picture<Sprite>("UI_Stick_Base");
        disc.raycastPadding = Vector4.one * -16f;                        // a little forgiving for the thumb
        RectTransform knob = Rect(ring, "Knob");
        knob.sizeDelta = new Vector2(100f, 100f);
        var face = knob.gameObject.AddComponent<Image>();
        face.sprite = Picture<Sprite>("UI_Stick_Knob");
        face.raycastTarget = false;
        var stick = ring.gameObject.AddComponent<TourStick>();
        stick.knob = knob;
        player.stick = stick;
    }

    static void AddFloorMirror(Transform rig, GameObject model, Camera eye, string files)
    {
        var mirror = rig.gameObject.AddComponent<TourFloorMirror>();
        mirror.eye = eye;
        mirror.copy = ShowroomMirrorProxy.Build(model, rig, files + "_Mirror.asset", files + "_Mirror.mat", mirror.floorHeight, out mirror.backdrop);
        mirror.copy.enabled = false;
    }

    // The look of the hall goes into a table for the shaders. The volume stays in the scene, switched off: it is where the look is set.
    static void AddPicture(GameObject rig, string hall, Camera eye)
    {
        Volume volume = Object.FindObjectsByType<Volume>(FindObjectsSortMode.None).First(v => v.isGlobal);
        volume.enabled = true;
        var picture = rig.AddComponent<TourPicture>();
        picture.table = ShowroomPictureTable.Build(volume, home + "/Generated/" + hall + "_Picture.asset");
        picture.enabled = false;
        picture.enabled = true;                                          // hand it over now
        volume.enabled = false;
        eye.allowHDR = false;
        UniversalAdditionalCameraData after = eye.GetUniversalAdditionalCameraData();      // nothing is left to do afterwards
        after.renderPostProcessing = false;
        after.antialiasing = AntialiasingMode.None;
        after.volumeLayerMask = 0;
        // An edge filter calms thin gold lines. TourSpeed.cs switches it on for a phone that hardly gets slower by it.
        var calm = rig.AddComponent<TourCalmLines>();
        calm.enabled = false;
        calm.eye = eye;
        calm.shader = Shader.Find("Hidden/Showroom/Calm Lines");
        rig.AddComponent<TourSpeed>().calmLines = calm;
    }

    // ---------------------------------------------------------------- Doors
    static bool AddDoor(Transform rig, GameObject model, DoorDef d)
    {
        GameObject go = Child(rig, "Door To " + d.Target);
        go.transform.SetPositionAndRotation(d.Foot, Quaternion.LookRotation(d.Out));
        var door = go.AddComponent<TourDoor>();
        door.targetScene = d.Target;
        door.leaves = d.Leaves == null ? new Transform[0]
            : model.GetComponentsInChildren<Transform>().Where(t => t.name.StartsWith(d.Leaves)).ToArray();

        var box = go.AddComponent<BoxCollider>();                        // what the finger hits: a little wider than the door
        box.isTrigger = true;
        box.center = new Vector3(0f, d.Height * 0.5f + 0.1f, 0f);
        box.size = new Vector3(d.HalfWidth * 2f + 0.3f, d.Height + 0.3f, 0.24f);

        Quaternion facing = Quaternion.Euler(0f, 180f, 0f);
        Renderer holo = Light(go.transform, "Hologram", 0, HoloSize, HoloSize, new Vector3(0f, d.HoloY, 0.12f), facing);
        if (door.leaves.Length > 0)
        {
            Renderer behind = Light(go.transform, "Light Behind", 1, d.HalfWidth * 2f, d.Height, new Vector3(0f, d.Height * 0.5f, -0.225f), facing);
            behind.gameObject.SetActive(false);
            door.lightBehind = behind.gameObject;
        }

        Material m = Mat("Mat_" + d.Label, "Showroom/Sign");
        m.SetTexture("_BaseMap", Picture<Texture2D>(d.Label));
        m.SetFloat("_Intensity", 1.4f);
        m.renderQueue = (int)RenderQueue.Transparent + 1;                // over the glass
        Renderer label = Quad(go.transform, "Label", m, LabelWidth, LabelWidth / LabelAspect, new Vector3(0f, d.HoloY - 0.055f, 0.125f), facing);

        door.hologram = holo;
        door.label = label;

        Transform spawn = Child(go.transform, "Spawn").transform;
        spawn.localPosition = new Vector3(0f, 0f, 1.6f);
        spawn.localRotation = Quaternion.Euler(0f, d.SpawnTurn, 0f);
        door.spawn = d.Hall == Gallery ? spawn : null;                   // the other halls have one door: they use their start
        return d.Leaves == null || door.leaves.Length == 2;
    }

    static Renderer Light(Transform parent, string name, int mode, float w, float h, Vector3 at, Quaternion turn)
    {
        Material m = Mat("Mat_" + name.Replace(" ", ""), "Showroom/Door Hologram");
        m.SetFloat("_Mode", mode);
        return Quad(parent, name, m, w, h, at, turn);
    }

    static Renderer Quad(Transform parent, string name, Material m, float w, float h, Vector3 at, Quaternion turn)
    {
        GameObject q = GameObject.CreatePrimitive(PrimitiveType.Quad);
        q.name = name;
        Object.DestroyImmediate(q.GetComponent<Collider>());
        q.transform.SetParent(parent, false);
        q.transform.localPosition = at;
        q.transform.localRotation = turn;
        q.transform.localScale = new Vector3(w, h, 1f);
        var r = q.GetComponent<MeshRenderer>();
        r.sharedMaterial = m;
        r.shadowCastingMode = ShadowCastingMode.Off;
        r.receiveShadows = false;
        r.lightProbeUsage = LightProbeUsage.Off;
        r.reflectionProbeUsage = ReflectionProbeUsage.Off;
        return r;
    }

    // ---------------------------------------------------------------- Assets
    static Material Mat(string name, string shader)
    {
        string path = home + "/Generated/" + name + ".mat";
        var m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null) { m = new Material(Shader.Find(shader)); AssetDatabase.CreateAsset(m, path); }
        EditorUtility.SetDirty(m);
        return m;
    }

    static T Picture<T>(string name) where T : Object
    {
        string path = home + "/Textures/" + name + ".png";
        var t = (TextureImporter)AssetImporter.GetAtPath(path);
        bool sprite = typeof(T) == typeof(Sprite);
        t.textureType = sprite ? TextureImporterType.Sprite : TextureImporterType.Default;
        if (sprite) t.spriteImportMode = SpriteImportMode.Single;
        t.mipmapEnabled = true;
        t.alphaIsTransparency = true;
        t.wrapMode = TextureWrapMode.Clamp;
        t.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<T>(path);
    }

    static void Folder(string parent, string name)
    {
        if (!AssetDatabase.IsValidFolder(parent + "/" + name)) AssetDatabase.CreateFolder(parent, name);
    }

    static GameObject Child(Transform parent, string name)
    {
        var go = new GameObject(name);
        go.transform.SetParent(parent, false);
        return go;
    }

    static RectTransform Rect(Transform parent, string name)
    {
        var go = new GameObject(name, typeof(RectTransform)) { layer = LayerMask.NameToLayer("UI") };
        go.transform.SetParent(parent, false);
        return (RectTransform)go.transform;
    }

    static void Stretch(RectTransform r)
    {
        r.anchorMin = Vector2.zero;
        r.anchorMax = Vector2.one;
        r.offsetMin = r.offsetMax = Vector2.zero;
    }
}
#endif
