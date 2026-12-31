// Fits the picture to the phone. One that cannot draw all pixels in time draws fewer and stretches the picture: one small step at
// a time, and only as long as that really helps. Every other phone tries an edge filter over the whole picture (TourCalmLines),
// which calms thin gold lines, and keeps it when frames take hardly longer. The stick and the words stay sharp.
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
        const float Dearest = 1.08f;                // the filter stays if a frame takes at most this part longer. Not under 1 / Helped
        static readonly float[] Steps = { 1f, 0.87f, 0.75f };

        const int Calm = -1;                        // the step before the first: all pixels and the edge filter

        public TourCalmLines calmLines;

        static int step;                            // kept from hall to hall
        static bool enough, tooDear, proven;        // no more smaller pictures / no filter on this phone / the filter is not what makes it slow
        static float before, plain, calm;           // time of a frame: before the last step, without the filter, with it

        float wait, span;
        int frames;

        public static float Scale => Steps[Mathf.Max(step, 0)];
        public static bool CalmLines => step == Calm;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { step = 0; enough = tooDear = proven = false; before = plain = calm = 0f; }

        void OnEnable() { Restart(); Use(step); }

        void OnDisable() { if (Application.isEditor) Use(0); }     // the project keeps its own setting

        void OnApplicationPause(bool paused) { Restart(); }

        void OnApplicationFocus(bool focus) { Restart(); }

        void Restart() { wait = Settle; span = 0f; frames = 0; }

        void Update()
        {
            if (TourState.Busy) { Restart(); return; }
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
                if (proven || now <= (plain <= Fast ? Fast : plain * Dearest)) return;
                calm = now;                                     // does the filter cost that much, or is the phone itself slower now (heat)?
                Use(0);
            }
            else if (calm > 0f)
            {
                bool innocent = now > calm * Helped;            // without it the phone is just as slow
                calm = 0f;
                if (innocent) { proven = true; UseCalm(now); } else tooDear = true;
            }
            else if (before > 0f && now > before * Helped)
            {
                // Fewer pixels did not help: back to the sharper picture for good. Such a phone waits for something else than
                // pixels, so it often has the filter for free.
                before = 0f;
                enough = true;
                Use(step - 1);
            }
            else if (now > Slow && step < Steps.Length - 1 && !enough)
            {
                before = now;
                Use(step + 1);
            }
            else
            {
                before = 0f;
                if (step == 0 && !tooDear) UseCalm(now);
            }
        }

        void UseCalm(float now)
        {
            plain = now;
            Use(Calm);
        }

        void Use(int number)
        {
            step = number;
            if (GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset urp) urp.renderScale = Scale;
            if (calmLines != null) calmLines.enabled = CalmLines;
        }
    }
}
