// What survives a scene change: which door the visitor just used, and the cream curtain that hides the loading.
using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace ShowroomTour
{
    public class TourState : MonoBehaviour
    {
        const float FadeTime = 0.45f;
        static readonly Color Cream = new Color(0.98f, 0.94f, 0.87f);
        static TourState instance;
        Image curtain;

        public static string CameFrom { get; private set; } = "";
        public static bool Busy { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetStatics() { instance = null; CameFrom = ""; Busy = false; }

        public static void Go(string scene)
        {
            if (Busy) return;
            if (!Application.CanStreamedLevelBeLoaded(scene))
            {
                Debug.LogError("[Showroom Tour] Scene '" + scene + "' is not in Build Settings. Run Showroom > Connect The Three Halls.");
                return;
            }
            if (instance == null) instance = Create();
            instance.StartCoroutine(instance.Load(scene));
        }

        static TourState Create()
        {
            var go = new GameObject("Showroom_Curtain", typeof(Canvas), typeof(TourState));
            DontDestroyOnLoad(go);
            var canvas = go.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 1000;
            var child = new GameObject("Curtain", typeof(RectTransform), typeof(Image));
            child.transform.SetParent(go.transform, false);
            var rect = (RectTransform)child.transform;
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = rect.offsetMax = Vector2.zero;
            var state = go.GetComponent<TourState>();
            state.curtain = child.GetComponent<Image>();
            state.curtain.raycastTarget = false;
            state.curtain.color = new Color(Cream.r, Cream.g, Cream.b, 0f);
            return state;
        }

        IEnumerator Load(string scene)
        {
            Busy = true;
            yield return Fade(0f, 1f);
            CameFrom = SceneManager.GetActiveScene().name;
            yield return SceneManager.LoadSceneAsync(scene);
            yield return Resources.UnloadUnusedAssets();        // only one hall stays in memory
            Busy = false;
            yield return Fade(1f, 0f);
        }

        IEnumerator Fade(float from, float to)
        {
            for (float t = 0f; t < 1f; t += Mathf.Min(Time.unscaledDeltaTime, 0.05f) / FadeTime)
            {
                SetAlpha(Mathf.Lerp(from, to, t));
                yield return null;
            }
            SetAlpha(to);
        }

        void SetAlpha(float a) { curtain.color = new Color(Cream.r, Cream.g, Cream.b, a); }
    }
}
