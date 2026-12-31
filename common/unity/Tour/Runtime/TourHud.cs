// TourHud.cs  -  temporary numbers in the top-left corner, for testing on a phone.
// Added by ShowroomTourSetup. To remove it: delete the TourHud line there and run Connect again.
using System.Text;
using UnityEngine;
using Unity.Profiling;
using UnityEngine.Profiling;

namespace ShowroomTour
{
    public class TourHud : MonoBehaviour
    {
        float span, frames, fps, frameMs;
        GUIStyle style, button;
        ProfilerRecorder drawCalls, setPasses, triangles;

        void OnEnable()
        {
            drawCalls = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
            setPasses = ProfilerRecorder.StartNew(ProfilerCategory.Render, "SetPass Calls Count");
            triangles = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
        }

        void OnDisable()
        {
            drawCalls.Dispose();
            setPasses.Dispose();
            triangles.Dispose();
        }

        void Update()
        {
            span += Time.unscaledDeltaTime;
            frames++;
            if (span >= 0.5f)                                   // averaged over half a second so the number is readable
            {
                fps = frames / span;
                frameMs = 1000f * span / frames;
                span = 0f;
                frames = 0f;
            }
        }

        void OnGUI()
        {
            if (style == null)
                style = new GUIStyle(GUI.skin.label) { fontSize = Mathf.Max(12, Screen.height / 46), richText = false, wordWrap = false };
            style.normal.textColor = Color.white;

            var s = new StringBuilder();
            s.AppendLine("FPS " + fps.ToString("F0") + "   frame " + frameMs.ToString("F1") + " ms");
            s.AppendLine("Draw calls " + drawCalls.LastValue + "   SetPass " + setPasses.LastValue);
            s.AppendLine("Triangles " + triangles.LastValue.ToString("N0"));
            s.AppendLine("Memory " + (Profiler.GetTotalAllocatedMemoryLong() / 1048576L) + " MB");
            float level = SystemInfo.batteryLevel;
            s.AppendLine("Battery " + (level >= 0f ? (level * 100f).ToString("F0") + "%" : "?") + "  " + SystemInfo.batteryStatus);
            s.AppendLine("Played " + (Time.realtimeSinceStartup / 60f).ToString("F1") + " min");
            s.Append("Temperature: not readable from Unity");

            int pad = style.fontSize / 2;
            Vector2 size = style.CalcSize(new GUIContent(s.ToString()));
            GUI.color = new Color(0f, 0f, 0f, 0.55f);
            GUI.DrawTexture(new Rect(8, 8, size.x + pad * 2, size.y + pad * 2), Texture2D.whiteTexture);
            GUI.color = Color.white;
            GUI.Label(new Rect(8 + pad, 8 + pad, size.x, size.y), s.ToString(), style);

            if (button == null) button = new GUIStyle(GUI.skin.button) { fontSize = style.fontSize };
            if (GUI.Button(new Rect(8, 16 + size.y + pad * 2, size.x + pad * 2, style.fontSize * 2.6f), "Floor mirror: " + (TourFloorMirror.On ? "ON" : "OFF"), button))
                TourFloorMirror.On = !TourFloorMirror.On;
        }
    }
}
