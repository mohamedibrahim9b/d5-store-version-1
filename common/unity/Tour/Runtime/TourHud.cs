// TourHud.cs  -  temporary numbers in the top-left corner, for testing on a phone: one small line, a tap opens the rest.
// Added by ShowroomTourSetup. To remove it: delete the TourHud line there and run Connect again.
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Unity.Profiling;
using UnityEngine.Profiling;

namespace ShowroomTour
{
    public class TourHud : MonoBehaviour, IPointerClickHandler
    {
        float span;
        int frames;
        static bool open;                                       // stays open in the next hall
        Text text;
        RectTransform box;
        readonly StringBuilder line = new StringBuilder(256);
        ProfilerRecorder drawCalls, triangles;

        void OnEnable()
        {
            drawCalls = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
            triangles = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            last = Time.unscaledTime;
        }

        void OnDisable()
        {
            drawCalls.Dispose();
            triangles.Dispose();
        }

        void Awake()
        {
            box = (RectTransform)transform;
            box.anchorMin = box.anchorMax = box.pivot = new Vector2(0f, 1f);
            box.anchoredPosition = new Vector2(20f, -20f);
            var back = gameObject.AddComponent<Image>();
            back.color = new Color(0f, 0f, 0f, 0.4f);
            back.raycastPadding = new Vector4(-20f, -30f, -30f, -20f);          // easier to hit than it looks
            var words = new GameObject("Numbers", typeof(RectTransform)) { layer = gameObject.layer };
            words.transform.SetParent(transform, false);
            text = words.AddComponent<Text>();
            text.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            text.fontSize = 30;
            text.color = new Color(1f, 1f, 1f, 0.9f);
            text.alignment = TextAnchor.MiddleCenter;
            text.horizontalOverflow = HorizontalWrapMode.Overflow;
            text.verticalOverflow = VerticalWrapMode.Overflow;
            text.raycastTarget = false;
            text.rectTransform.anchorMin = Vector2.zero;
            text.rectTransform.anchorMax = Vector2.one;
            text.rectTransform.offsetMin = text.rectTransform.offsetMax = Vector2.zero;
            Write(0f, 0f);
        }

        public void OnPointerClick(PointerEventData e)
        {
            open = !open;
            span = 1f;                                          // write it again at once
        }

        void Update()
        {
            span += Time.unscaledDeltaTime;
            frames++;
            if (span < 0.5f) return;                            // averaged over half a second so the number is readable
            float real = Mathf.Max(Time.unscaledTime - last, 1e-3f);
            Write(frames / real, 1000f * real / frames);
            last = Time.unscaledTime;
            span = 0f;
            frames = 0;
        }
        float last;

        void Write(float fps, float ms)
        {
            line.Clear();
            if (fps > 0f) line.Append(Mathf.RoundToInt(fps)); else line.Append("..");
            line.Append(" FPS");
            if (open)
            {
                line.Append("   ").Append(ms.ToString("F1")).Append(" ms");
                line.Append("\nPicture ").Append(Mathf.RoundToInt(TourSpeed.Scale * 100f)).Append("%  ").Append(Screen.width).Append(" x ").Append(Screen.height).Append(TourSpeed.CalmLines ? "  calm lines" : "");
                line.Append("\nDraws ").Append(drawCalls.LastValue).Append("   Triangles ").Append(triangles.LastValue);
                line.Append("\nMemory ").Append(Profiler.GetTotalAllocatedMemoryLong() / 1048576L).Append(" MB");
                float level = SystemInfo.batteryLevel;
                line.Append("   Battery ").Append(level >= 0f ? Mathf.RoundToInt(level * 100f) + "%" : "?");
                line.Append("\nPlayed ").Append((Time.realtimeSinceStartup / 60f).ToString("F1")).Append(" min");
            }
            text.text = line.ToString();
            box.sizeDelta = new Vector2(text.preferredWidth + 28f, text.preferredHeight + 14f);
        }
    }
}
