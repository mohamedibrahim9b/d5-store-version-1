// Walks through the whole tour by itself, through the real buttons, and writes pictures and "AUTO ..." lines.
// Started by tools/unity.sh walk. Only compiled into that test build (TOUR_TEST), never into the app.
#if TOUR_TEST
using System.Collections;
using System.Collections.Generic;
using System.IO;
using ShowroomTour;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

public class ShowroomAutopilot : MonoBehaviour
{
    static string folder;
    ProfilerRecorder draws, triangles;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Boot()
    {
        string[] a = System.Environment.GetCommandLineArgs();
        int i = System.Array.IndexOf(a, "-shots");
        if (i < 0) return;
        folder = a[i + 1];
        Directory.CreateDirectory(folder);
        var g = new GameObject("Autopilot");
        DontDestroyOnLoad(g);
        g.AddComponent<ShowroomAutopilot>();
    }

    static TourPlayer Visitor => FindFirstObjectByType<TourPlayer>();

    IEnumerator Start()
    {
        QualitySettings.vSyncCount = 0;
        Time.captureFramerate = 20;                       // same steps on a slow computer
        draws = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count", 4);
        triangles = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count", 4);
        Sharp(false);
        yield return Wait(.6f);
        yield return Picture("01_gallery");
        yield return CalmLines();
        yield return Stick(1.7f);

        foreach (string hall in new[] { "SneakersHall", "KidsHall" })
        {
            if (hall == "KidsHall") Teleport(new Vector3(0, 0, -1.5f));
            yield return Aim("Door To " + hall);
            yield return Picture("02_door_" + hall);
            yield return Press("Door To " + hall, hall);
            yield return Picture("03_" + hall);
            yield return Stick(1.6f);
            yield return Aim("Door To GalleryHall");
            yield return Press("Door To GalleryHall", "GalleryHall");
        }

        Teleport(new Vector3(0, 0, -8f));
        yield return Yaw(0);
        yield return Drag(Vector2.right);
        yield return Yaw(0);
        yield return Drag(Vector2.up);
        yield return Pinch(.1f, .32f, true);
        yield return Pinch(.32f, .1f, false);

        Teleport(new Vector3(0, 0, -12f));
        yield return Yaw(180);
        yield return Stick(4f);
        Check(Visitor.transform.position.z > -16f, "wall stops the visitor, z=" + Visitor.transform.position.z.ToString("F2") + " (wall at -16)");
        Teleport(new Vector3(0, 0, 5f));
        yield return Yaw(0);
        yield return Stick(3.5f);
        Check(Visitor.transform.position.y > .8f, "stairs carry the visitor, height=" + Visitor.transform.position.y.ToString("F2") + " (landing 0.90)");
        yield return Picture("04_landing");

        if (failed) { Debug.LogError("AUTO FAILED"); Application.Quit(1); }
        else { Debug.Log("AUTO DONE"); Application.Quit(0); }
    }

    // ---------------------------------------------------------------- Helpers
    bool failed;
    void Check(bool good, string what) { if (!good) failed = true; Debug.Log("AUTO " + (good ? "ok: " : "WRONG: ") + what); }

    static IEnumerator Wait(float seconds) { float end = Time.time + seconds; while (Time.time < end) yield return null; }

    static void Teleport(Vector3 to)
    {
        var body = Visitor.GetComponent<CharacterController>();
        body.enabled = false;
        Visitor.transform.position = to;
        body.enabled = true;
    }

    static IEnumerator Yaw(float to)
    {
        float degrees = 95f / Mathf.Min(Screen.width, Screen.height);
        Visitor.Look(new Vector2(Mathf.DeltaAngle(Visitor.transform.eulerAngles.y, to) / degrees, 0));
        yield return null;
    }

    static IEnumerator Aim(string door)
    {
        Vector3 way = GameObject.Find(door).transform.position - Visitor.transform.position;
        yield return Yaw(Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg);
        yield return Wait(.2f);
    }

    /// What a finger at this place would really touch.
    static GameObject Top(PointerEventData e)
    {
        var hits = new List<RaycastResult>();
        EventSystem.current.RaycastAll(e, hits);
        return hits[0].gameObject;
    }

    IEnumerator Stick(float seconds)
    {
        var stick = FindFirstObjectByType<TourStick>();
        var c = new Vector3[4];
        ((RectTransform)stick.transform).GetWorldCorners(c);
        Vector2 middle = (c[0] + c[2]) / 2f;
        var e = new PointerEventData(EventSystem.current) { pointerId = 1, position = middle };
        GameObject top = Top(e);
        Check(top == stick.gameObject, "stick can be touched (" + top.name + ")");
        Vector3 before = Visitor.transform.position;
        ExecuteEvents.Execute(top, e, ExecuteEvents.pointerDownHandler);
        e.position = middle + Vector2.up * (c[2].x - c[0].x) * .45f;
        ExecuteEvents.Execute(top, e, ExecuteEvents.dragHandler);
        yield return Wait(seconds);
        ExecuteEvents.Execute(top, e, ExecuteEvents.pointerUpHandler);
        float walked = Vector3.Distance(before, Visitor.transform.position);
        Check(walked > .5f, "stick walked " + walked.ToString("F2") + " m");
        yield return Wait(.3f);
    }

    /// One finger across a fifth of the screen: the view has to turn the same way.
    IEnumerator Drag(Vector2 way)
    {
        float m = Mathf.Min(Screen.width, Screen.height);
        var e = new PointerEventData(EventSystem.current) { pointerId = 7, position = new Vector2(Screen.width * .6f, Screen.height * .5f) };
        GameObject top = Top(e);
        Vector3 before = Visitor.eye.transform.forward, right = Visitor.eye.transform.right;
        ExecuteEvents.Execute(top, e, ExecuteEvents.pointerDownHandler);
        for (int i = 0; i < 5; i++)
        {
            e.delta = way * m * .04f;
            e.position += e.delta;
            ExecuteEvents.Execute(top, e, ExecuteEvents.dragHandler);
            yield return null;
        }
        ExecuteEvents.Execute(top, e, ExecuteEvents.pointerUpHandler);
        Vector3 now = Visitor.eye.transform.forward;
        float turned = way.x != 0 ? Vector3.Dot(now, right) : now.y - before.y;
        Check(turned > .1f, "finger to the " + (way.x != 0 ? "right" : "top") + " turns the view there, " + turned.ToString("F2"));
    }

    /// Two fingers. a, b: their distance from the middle at the start and at the end, in screen heights.
    IEnumerator Pinch(float a, float b, bool forward)
    {
        float m = Mathf.Min(Screen.width, Screen.height), z = Visitor.transform.position.z;
        var centre = new Vector2(Screen.width * .6f, Screen.height * .5f);
        var one = new PointerEventData(EventSystem.current) { pointerId = 5, position = centre + Vector2.left * a * m };
        var two = new PointerEventData(EventSystem.current) { pointerId = 6, position = centre + Vector2.right * a * m };
        GameObject top = Top(one);
        ExecuteEvents.Execute(top, one, ExecuteEvents.pointerDownHandler);
        ExecuteEvents.Execute(top, two, ExecuteEvents.pointerDownHandler);
        for (int i = 1; i <= 10; i++)
        {
            float k = Mathf.Lerp(a, b, i / 10f) * m;
            one.position = centre + Vector2.left * k;
            two.position = centre + Vector2.right * k;
            ExecuteEvents.Execute(top, one, ExecuteEvents.dragHandler);
            ExecuteEvents.Execute(top, two, ExecuteEvents.dragHandler);
            yield return null;
        }
        ExecuteEvents.Execute(top, one, ExecuteEvents.pointerUpHandler);
        ExecuteEvents.Execute(top, one, ExecuteEvents.pointerClickHandler);
        ExecuteEvents.Execute(top, two, ExecuteEvents.pointerUpHandler);
        yield return null;
        float moved = Visitor.transform.position.z - z;
        yield return Wait(1.5f);
        float after = Mathf.Abs(Visitor.transform.position.z - z - moved);
        Check(after < .01f, "visitor stands still when the fingers do, drifted " + after.ToString("F3") + " m");
        Check(forward ? moved > .5f : moved < -.5f, "pinch moved " + moved.ToString("F2") + " m");
    }

    IEnumerator Press(string door, string expected)
    {
        var d = GameObject.Find(door).GetComponent<TourDoor>();
        var e = new PointerEventData(EventSystem.current)
            { pointerId = 2, position = Visitor.eye.WorldToScreenPoint(d.transform.position + Vector3.up * 1.3f) };
        ExecuteEvents.Execute(Top(e), e, ExecuteEvents.pointerClickHandler);
        float start = Time.realtimeSinceStartup;
        while (SceneManager.GetActiveScene().name != expected || TourState.Busy)
        {
            if (Time.realtimeSinceStartup - start > 60f) { Debug.LogError("AUTO FAILED: never arrived in " + expected); Application.Quit(2); yield break; }
            yield return null;
        }
        Check(true, "entered " + expected);
        yield return Wait(.8f);
    }

    /// Low resolution between the pictures, so a computer without a graphics card gets through quickly.
    static void Sharp(bool on)
    {
        var rp = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
        rp.renderScale = on ? 1f : .1f;
        rp.msaaSampleCount = on ? 4 : 1;
    }

    // the newest value can belong to a frame that is not finished: 0
    static long Most(ProfilerRecorder r)
    {
        long most = 0;
        for (int i = 0; i < r.Count; i++) most = System.Math.Max(most, r.GetSample(i).Value);
        return most;
    }

    /// The edge filter of fast phones shows the same picture: same way up, same colours, only calmer edges.
    IEnumerator CalmLines()
    {
        yield return Picture("05_plain");
        Color32[] plain = last;
        yield return Picture("05_calm_lines", true);
        long all = 0;
        for (int i = 0; i < plain.Length; i++)
            all += Mathf.Abs(plain[i].r - last[i].r) + Mathf.Abs(plain[i].g - last[i].g) + Mathf.Abs(plain[i].b - last[i].b);
        float apart = all / (3f * plain.Length);
        Check(plain.Length == last.Length && apart > .05f && apart < 3f, "edge filter shows the same picture, " + apart.ToString("F2") + " of 255 apart");
    }

    Color32[] last;

    IEnumerator Picture(string name, bool calmLines = false)
    {
        Time.timeScale = 0;
        Sharp(true);
        var speed = FindFirstObjectByType<TourSpeed>();
        speed.enabled = false;                            // it measures this computer, and would change the picture
        speed.calmLines.enabled = false;
        speed.calmLines.enabled = calmLines;
        yield return null;
        yield return null;
        yield return new WaitForEndOfFrame();
        Texture2D t = ScreenCapture.CaptureScreenshotAsTexture();
        File.WriteAllBytes(Path.Combine(folder, name + ".png"), t.EncodeToPNG());
        last = t.GetPixels32();
        Destroy(t);
        Debug.Log("AUTO picture " + name + ": draws=" + Most(draws) + " triangles=" + Most(triangles));
        speed.calmLines.enabled = false;
        Sharp(false);
        Time.timeScale = 1;
        yield return null;
    }
}
#endif
