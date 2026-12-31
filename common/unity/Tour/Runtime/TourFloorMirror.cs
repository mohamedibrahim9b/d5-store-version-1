// Live reflection of the hall in the polished floor.
// A second camera draws a light copy of the hall upside down into a small picture, and the floor shader (Showroom/Baked Hall)
// shows it. The copy is one draw call, see ShowroomMirrorProxy.cs. Switch it off with TourFloorMirror.On = false.
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ShowroomTour
{
    [DefaultExecutionOrder(1000)]               // after the visitor has moved
    public class TourFloorMirror : MonoBehaviour
    {
        public static bool On = true;

        public const int Layer = 4;                             // built-in "Water" layer: the copy is seen by the mirror only

        public Camera eye;
        public Renderer copy;                                   // stays off in the editor, it lies exactly on the real hall
        [ColorUsage(false, true)] public Color backdrop = Color.black;      // linear, shows through gaps in the copy
        public float floorHeight = 0f;
        [Range(0.25f, 1f)] public float size = 0.4f;            // picture size compared with the screen
        [Range(0f, 12f)] public float blur = 3f;                // 0 = perfect mirror. Things far above the floor blur more, as on real stone
        const int LongestSide = 1100;

        static readonly int Picture = Shader.PropertyToID("_ShowroomMirrorPicture"), Settings = Shader.PropertyToID("_ShowroomMirror");
        Camera mirror;
        RenderTexture picture;

        void Awake()
        {
            var go = new GameObject("Floor Mirror Camera");
            go.transform.SetParent(transform, false);
            mirror = go.AddComponent<Camera>();
            mirror.enabled = false;
            mirror.depth = eye.depth - 1f;                      // drawn just before the visitor's camera
            mirror.clearFlags = CameraClearFlags.SolidColor;
            mirror.backgroundColor = backdrop.gamma;
            mirror.cullingMask = 1 << Layer;
            eye.cullingMask &= ~(1 << Layer);
            copy.enabled = true;
            mirror.nearClipPlane = eye.nearClipPlane;
            mirror.farClipPlane = eye.farClipPlane;
            mirror.useOcclusionCulling = false;
            UniversalAdditionalCameraData extra = mirror.GetUniversalAdditionalCameraData();
            extra.renderPostProcessing = false;                 // the visitor's camera grades the finished picture
            extra.renderShadows = false;
            extra.requiresColorOption = extra.requiresDepthOption = CameraOverrideOption.Off;
        }

        void OnEnable()
        {
            RenderPipelineManager.beginCameraRendering += Begin;
            RenderPipelineManager.endCameraRendering += End;
        }

        void OnDisable()
        {
            RenderPipelineManager.beginCameraRendering -= Begin;
            RenderPipelineManager.endCameraRendering -= End;
            Shader.SetGlobalVector(Settings, Vector4.zero);
            if (mirror != null) { mirror.enabled = false; mirror.targetTexture = null; }
            if (picture != null) { picture.Release(); Destroy(picture); picture = null; }
        }

        // A mirrored picture turns every face around.
        void Begin(ScriptableRenderContext context, Camera cam) { if (cam == mirror) GL.invertCulling = true; }
        void End(ScriptableRenderContext context, Camera cam) { if (cam == mirror) GL.invertCulling = false; }

        void LateUpdate()
        {
            bool draw = On && eye != null && eye.transform.position.y > floorHeight;
            mirror.enabled = draw;
            if (!draw) { Shader.SetGlobalVector(Settings, Vector4.zero); return; }

            float k = Mathf.Min(size, LongestSide / (float)Mathf.Max(eye.pixelWidth, eye.pixelHeight));
            int w = Mathf.Max(16, Mathf.RoundToInt(eye.pixelWidth * k)), h = Mathf.Max(16, Mathf.RoundToInt(eye.pixelHeight * k));
            if (picture == null || picture.width != w || picture.height != h)
            {
                mirror.targetTexture = null;
                if (picture != null) { picture.Release(); Destroy(picture); }
                picture = new RenderTexture(w, h, 24, RenderTextureFormat.DefaultHDR)      // 16 bits lose light strips 2 mm off a wall
                    { name = "Floor Mirror", useMipMap = true, autoGenerateMips = true, filterMode = FilterMode.Trilinear, wrapMode = TextureWrapMode.Clamp };
                mirror.targetTexture = picture;
                Shader.SetGlobalTexture(Picture, picture);
            }

            // blur in picture pixels for a ray that is spread by an angle of 1
            float spread = blur * h / (2f * Mathf.Tan(eye.fieldOfView * Mathf.Deg2Rad / 2f));
            Shader.SetGlobalVector(Settings, new Vector4(1f, floorHeight, spread, 0f));

            Vector3 at = eye.transform.position;
            mirror.transform.position = new Vector3(at.x, 2f * floorHeight - at.y, at.z);      // the shaders read the view point from here
            Matrix4x4 flip = Matrix4x4.identity;
            flip.m11 = -1f;
            flip.m13 = 2f * floorHeight;
            mirror.worldToCameraMatrix = eye.worldToCameraMatrix * flip;
            mirror.fieldOfView = eye.fieldOfView;
            mirror.aspect = eye.aspect;
            mirror.ResetProjectionMatrix();
            // cut everything at the floor and below, the floor itself included
            Matrix4x4 view = mirror.worldToCameraMatrix;
            Vector3 normal = view.MultiplyVector(Vector3.up).normalized, point = view.MultiplyPoint(new Vector3(at.x, floorHeight + 0.004f, at.z));
            mirror.projectionMatrix = mirror.CalculateObliqueMatrix(new Vector4(normal.x, normal.y, normal.z, -Vector3.Dot(point, normal)));
        }
    }
}
