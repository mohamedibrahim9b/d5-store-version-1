// Called by tools/unity.sh flicker. What a still picture cannot show: every view is taken again half a millimetre further and
// turned by half a pixel and one pixel. tools/flicker.py compares them. This is the picture without
// the edge filter that TourSpeed.cs adds on fast phones: the harder case, and the filter would hide faults of the model.
using System.IO;
using System.Linq;
using System.Reflection;
using ShowroomTour;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

public static class ShowroomFlicker
{
    const int W = 786, H = 1450;            // a phone held upright, two pixels per point
    const float Fov = 76f;
    static RenderTexture target;
    static Texture2D read;

    static void Shot(TourFloorMirror floor, Camera eye, string name)
    {
        const BindingFlags hidden = BindingFlags.NonPublic | BindingFlags.Instance;
        typeof(TourFloorMirror).GetMethod("LateUpdate", hidden).Invoke(floor, null);
        eye.Render();
        RenderTexture.active = target;
        read.ReadPixels(new Rect(0, 0, W, H), 0, 0);
        RenderTexture.active = null;
        File.WriteAllBytes("Out/flicker/" + name + ".raw", read.GetRawTextureData());
    }

    public static void Run()
    {
        const BindingFlags hidden = BindingFlags.NonPublic | BindingFlags.Instance;
        if (Directory.Exists("Out/flicker")) Directory.Delete("Out/flicker", true);
        Directory.CreateDirectory("Out/flicker");
        foreach (string hall in new[] { "SneakersHall", "KidsHall", "GalleryHall" })
        {
            EditorSceneManager.OpenScene("Assets/ShowroomTour/Scenes/" + hall + ".unity");
            target = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            read = new Texture2D(W, H, TextureFormat.RGB24, false);
            foreach (var c in Object.FindObjectsByType<Canvas>(FindObjectsSortMode.None)) c.enabled = false;
            foreach (var r in Object.FindObjectsByType<TourDoor>(FindObjectsSortMode.None).SelectMany(d => d.GetComponentsInChildren<Renderer>())) r.enabled = false;
            var floor = Object.FindFirstObjectByType<TourFloorMirror>();
            Camera eye = floor.eye;
            eye.targetTexture = target;
            eye.aspect = (float)W / H;
            eye.fieldOfView = Fov;
            Vector3[] spots = hall == "GalleryHall" ? new[] { new Vector3(0, 0, -11), new Vector3(0, 0, -5), new Vector3(0, 0, 1), new Vector3(0, 0, 6) }
                : hall == "KidsHall" ? new[] { new Vector3(0, 0, -3), new Vector3(0, 0, 0), new Vector3(0, 0, 2.4f) }
                : new[] { new Vector3(0, 0, -4), new Vector3(0, 0, 0), new Vector3(0, 0, 4) };
            float pixel = 2f * Mathf.Tan(Fov / 2f * Mathf.Deg2Rad) / H * Mathf.Rad2Deg;
            for (int s = 0; s < spots.Length; s++)
                for (int y = 0; y < 8; y++)
                    for (int f = 0; f < 4; f++)
                    {
                        eye.transform.rotation = Quaternion.Euler(8f, y * 45f + (f > 1 ? (f - 1) * 0.5f * pixel : 0f), 0f);
                        eye.transform.position = spots[s] + Vector3.up * TourPlayer.EyeHeight + (f == 1 ? eye.transform.forward * 0.0005f : Vector3.zero);
                        Shot(floor, eye, hall + "_" + s + "_" + y + "_" + f);
                    }
            // the floor in front of the visitor, with and without what it mirrors
            eye.transform.SetPositionAndRotation(new Vector3(0, TourPlayer.EyeHeight, hall == "GalleryHall" ? -12f : -4.5f), Quaternion.Euler(18f, 0f, 0f));
            Shot(floor, eye, hall + "_floor");
            typeof(TourFloorMirror).GetMethod("OnDisable", hidden).Invoke(floor, null);
            eye.targetTexture = null;
        }
        Debug.Log("PICTURES OK, for the flicker test");
        EditorApplication.Exit(0);
    }
}
