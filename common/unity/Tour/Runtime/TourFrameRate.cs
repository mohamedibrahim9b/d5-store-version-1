// TourFrameRate.cs  -  asks for 60 frames a second at startup.
// Without this, Unity on Android stays at 30 by default, which is what the phone test showed (FPS 30, 33.3 ms per frame).
using UnityEngine;

namespace ShowroomTour
{
    public static class TourFrameRate
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Apply()
        {
            QualitySettings.vSyncCount = 0;          // let the target below decide, not the screen refresh
#if UNITY_WEBGL && !UNITY_EDITOR
            Application.targetFrameRate = -1;        // a browser keeps its own rhythm, a fixed number makes it stutter
#else
            Application.targetFrameRate = 60;
#endif
        }
    }
}
