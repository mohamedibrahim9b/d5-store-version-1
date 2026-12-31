// While this is on, the visitor's camera draws into a picture, and a second camera shows it on the screen through the shader
// Showroom/Calm Lines: one pass over the screen, where the edge filter of Unity needs two and smears letters.
// TourSpeed.cs switches it on and off.
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ShowroomTour
{
    public class TourCalmLines : MonoBehaviour
    {
        const int Layer = 31;                       // only the sheet that shows the picture is on it

        public Camera eye;
        public Shader shader;

        RenderTexture picture;
        Material material;
        GameObject show;
        Mesh square;

        void OnEnable()
        {
            material = new Material(shader) { hideFlags = HideFlags.DontSave };
            show = new GameObject("Calm Lines") { hideFlags = HideFlags.DontSave, layer = Layer };
            show.transform.SetParent(transform, false);
            show.transform.localPosition = new Vector3(0f, -100f, 0f);
            var screen = show.AddComponent<Camera>();
            screen.orthographic = true;
            screen.orthographicSize = 1f;
            screen.nearClipPlane = 0f;
            screen.farClipPlane = 2f;
            screen.cullingMask = 1 << Layer;
            screen.clearFlags = CameraClearFlags.SolidColor;
            screen.backgroundColor = Color.black;
            screen.depth = eye.depth + 1f;
            screen.allowHDR = screen.allowMSAA = screen.useOcclusionCulling = false;
            UniversalAdditionalCameraData more = screen.GetUniversalAdditionalCameraData();
            more.renderShadows = more.renderPostProcessing = false;
            more.requiresColorOption = more.requiresDepthOption = CameraOverrideOption.Off;

            var sheet = new GameObject("Picture", typeof(MeshFilter), typeof(MeshRenderer)) { hideFlags = HideFlags.DontSave, layer = Layer };
            sheet.transform.SetParent(show.transform, false);
            sheet.transform.localPosition = Vector3.forward;
            sheet.GetComponent<MeshFilter>().sharedMesh = square = new Mesh
            {
                name = "Screen", hideFlags = HideFlags.DontSave,
                vertices = new[] { new Vector3(-0.5f, -0.5f), new Vector3(-0.5f, 0.5f), new Vector3(0.5f, 0.5f), new Vector3(0.5f, -0.5f) },
                triangles = new[] { 0, 1, 2, 0, 2, 3 }
            };
            var r = sheet.GetComponent<MeshRenderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            eye.cullingMask &= ~(1 << Layer);
            Fit();
        }

        void OnDisable()
        {
            if (eye != null) eye.targetTexture = null;
            if (picture != null) { picture.Release(); DestroyImmediate(picture); picture = null; }
            if (show != null) DestroyImmediate(show);
            if (material != null) DestroyImmediate(material);
            if (square != null) DestroyImmediate(square);
        }

        void Update() { if (picture == null || picture.width != Screen.width || picture.height != Screen.height || !picture.IsCreated()) Fit(); }

        void Fit()
        {
            if (Screen.width < 8 || Screen.height < 8) return;
            eye.targetTexture = null;
            if (picture != null) { picture.Release(); DestroyImmediate(picture); }
            picture = new RenderTexture(Screen.width, Screen.height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB)
                { name = "Calm Lines", antiAliasing = Mathf.Max(1, QualitySamples()), filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp, useMipMap = false };
            picture.Create();
            material.SetTexture("_Picture", picture);
            eye.targetTexture = picture;
        }

        static int QualitySamples() { return GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset urp ? urp.msaaSampleCount : 4; }
    }
}
