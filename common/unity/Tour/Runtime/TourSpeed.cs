// Fits the picture to the phone. One that has time left also calms the thin gold lines (an edge filter over the whole picture).
// One that cannot draw all pixels in time draws fewer and stretches the picture: one small step at a time, and only as long
// as that really helps. The stick and the words stay sharp.
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace ShowroomTour
{
    public class TourSpeed : MonoBehaviour
    {
        const float Fast = 0.0175f;                 // seconds per frame: over 57 frames per second
        const float Slow = 0.0195f;                 // under 51
        const float Settle = 1.5f, Window = 2f;     // seconds that are left out after a change, and measured
        const float Helped = 0.93f;                 // a step stays if a frame takes at most this part of the time it took before
        static readonly float[] Steps = { 1f, 0.87f, 0.75f };

        const int Calm = -1;                        // the step before the first: all pixels and the edge filter

        public Camera eye;

        static int step;                            // kept from hall to hall
        static bool done, tried;
        static float before;                        // time of a frame before the last step

        float wait, span;
        int frames;

        public static float Scale => Steps[Mathf.Max(step, 0)];
        public static bool CalmLines => step == Calm;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { step = 0; done = tried = false; before = 0f; }

        void OnEnable() { Restart(); Use(step); }

        void OnDisable() { if (Application.isEditor) Use(0); }     // the project keeps its own setting

        void OnApplicationPause(bool paused) { Restart(); }

        void OnApplicationFocus(bool focus) { Restart(); }

        void Restart() { wait = Settle; span = 0f; frames = 0; }

        void Update()
        {
            if (done || TourState.Busy) { Restart(); return; }
            float dt = Time.unscaledDeltaTime;
            if (wait > 0f) { wait -= dt; return; }
            span += dt;
            frames++;
            if (span < Window) return;
            Judge(span / frames);
            Restart();
        }

        void Judge(float now)
        {
            if (step == Calm)
            {
                if (now > Fast) Use(0);                         // it costs too much here, and is not tried again
            }
            else if (before > 0f && now > before * Helped)
            {
                // fewer pixels did not help (a phone that saves its battery, say): back to the sharper picture, and leave it
                done = true;
                Use(step - 1);
            }
            else if (now > Slow && step < Steps.Length - 1)
            {
                before = now;
                Use(step + 1);
            }
            else
            {
                before = 0f;
                if (now > Fast || step > 0 || tried) return;
                tried = true;
                Use(Calm);
            }
        }

        void Use(int number)
        {
            step = number;
            if (GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset urp) urp.renderScale = Scale;
            if (eye != null) eye.GetUniversalAdditionalCameraData().renderPostProcessing = CalmLines;
        }
    }
}
