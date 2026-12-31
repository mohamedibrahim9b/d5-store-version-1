// Live reflection of the hall in the polished floor.
// A light copy of the hall is drawn upside down into a small picture, and the floor shader (Showroom/Baked Hall) shows it.
// One draw call without a camera of its own, see ShowroomMirrorProxy.cs. Switch it off with TourFloorMirror.On = false.
using UnityEngine;
using UnityEngine.Rendering;

namespace ShowroomTour
{
    [DefaultExecutionOrder(1000)]               // after the visitor has moved
    public class TourFloorMirror : MonoBehaviour
    {
        public static bool On = true;

        public Camera eye;
        public MeshRenderer copy;                               // always off: it lies exactly on the real hall
        [ColorUsage(false, true)] public Color backdrop = Color.black;      // linear, shows through gaps in the copy
        public float floorHeight = 0f;
        [Range(0.25f, 1f)] public float size = 0.4f;            // picture size compared with the screen
        [Range(0f, 12f)] public float blur = 1.5f;                // 0 = perfect mirror. Things far above the floor blur more, as on real stone
        const int LongestSide = 1100;
        // Light that is written as 1. The picture has eight bits per colour, not a format for bright light: many phones draw no
        // smooth edges in those, and then every light strip in the floor breaks into beads. It is also half as much to move.
        const float Brightest = 8f;

        static readonly int Picture = Shader.PropertyToID("_ShowroomMirrorPicture"), Settings = Shader.PropertyToID("_ShowroomMirror"),
                            Drawn = Shader.PropertyToID("_ShowroomMirrorDrawn");
        RenderTexture picture;
        CommandBuffer steps;

        void OnDisable()
        {
            Shader.SetGlobalVector(Settings, Vector4.zero);
            if (picture != null) { picture.Release(); DestroyImmediate(picture); picture = null; }
            if (steps != null) { steps.Release(); steps = null; }
        }

        void LateUpdate()
        {
            if (!On || eye == null || eye.transform.position.y <= floorHeight) { Shader.SetGlobalVector(Settings, Vector4.zero); return; }

            float k = Mathf.Min(size, LongestSide / (float)Mathf.Max(eye.pixelWidth, eye.pixelHeight));
            int w = Mathf.Max(16, Mathf.RoundToInt(eye.pixelWidth * k)), h = Mathf.Max(16, Mathf.RoundToInt(eye.pixelHeight * k));
            if (picture == null || picture.width != w || picture.height != h)
            {
                if (picture != null) { picture.Release(); DestroyImmediate(picture); }
                picture = new RenderTexture(w, h, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB)
                    { name = "Floor Mirror", useMipMap = true, autoGenerateMips = false, filterMode = FilterMode.Trilinear, wrapMode = TextureWrapMode.Clamp };
                Shader.SetGlobalTexture(Picture, picture);
            }

            Matrix4x4 flip = Matrix4x4.identity;
            flip.m11 = -1f;
            flip.m13 = 2f * floorHeight;
            Matrix4x4 view = eye.worldToCameraMatrix * flip;
            // cut everything at the floor and below, the floor itself included
            Vector3 at = eye.transform.position, normal = view.MultiplyVector(Vector3.up).normalized;
            Vector3 point = view.MultiplyPoint(new Vector3(at.x, floorHeight + 0.004f, at.z));
            Matrix4x4 lens = eye.CalculateObliqueMatrix(new Vector4(normal.x, normal.y, normal.z, -Vector3.Dot(point, normal)));

            if (steps == null) steps = new CommandBuffer { name = "Floor Mirror" };
            steps.Clear();
            // drawn with smooth edges, or a light strip breaks into dots. 24 bits: 16 lose light strips that lie 2 mm off a wall
            steps.GetTemporaryRT(Drawn, picture.width, picture.height, 24, FilterMode.Bilinear, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB, 4);
            steps.SetRenderTarget(Drawn, RenderBufferLoadAction.DontCare, RenderBufferStoreAction.Store,
                                  RenderBufferLoadAction.DontCare, RenderBufferStoreAction.DontCare);
            steps.ClearRenderTarget(true, true, (backdrop / Brightest).gamma);
            steps.SetViewProjectionMatrices(view, lens);
            steps.SetInvertCulling(true);                       // a mirrored picture turns every face around
            steps.DrawMesh(copy.GetComponent<MeshFilter>().sharedMesh, copy.localToWorldMatrix, copy.sharedMaterial, 0, 0);
            steps.SetInvertCulling(false);
            // A browser makes no softer pictures from one with smooth edges, so they are made from a copy. The floor shader reads them.
            steps.Blit(Drawn, picture);
            steps.GenerateMips(picture);
            steps.ReleaseTemporaryRT(Drawn);

            // blur in picture pixels for a ray that is spread by an angle of 1
            float spread = blur * h / (2f * Mathf.Tan(eye.fieldOfView * Mathf.Deg2Rad / 2f));
            Shader.SetGlobalVector(Settings, new Vector4(1f, floorHeight, spread, Brightest));
            Graphics.ExecuteCommandBuffer(steps);
        }
    }
}
