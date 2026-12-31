// Called by tools/unity.sh flicker. What a still picture cannot show: every view is taken again half a millimetre further and
// turned by half a pixel and one pixel. tools/flicker.py compares them. This is the picture without the edge filter that
// TourSpeed.cs adds on fast phones: the harder case, and the filter would hide faults of the model.
// Takes the three halls of the tour from fixed places, and every other hall from the places of its VIEWS. Signs with solid
// letters are looked at once more from the side, where thin letters crawl most.
using System.Collections.Generic;
using System.Globalization;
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

    static readonly Dictionary<string, Vector3[]> Spots = new Dictionary<string, Vector3[]>
    {
        { "GalleryHall", new[] { new Vector3(0, 0, -11), new Vector3(0, 0, -5), new Vector3(0, 0, 1), new Vector3(0, 0, 6) } },
        { "KidsHall", new[] { new Vector3(0, 0, -3), new Vector3(0, 0, 0), new Vector3(0, 0, 2.4f) } },
        { "SneakersHall", new[] { new Vector3(0, 0, -4), new Vector3(0, 0, 0), new Vector3(0, 0, 4) } },
    };

    [System.Serializable] class Data { public Place[] shots; }
    [System.Serializable] class Place { public float[] from; }

    static float Pixel => 2f * Mathf.Tan(Fov / 2f * Mathf.Deg2Rad) / H * Mathf.Rad2Deg;      // degrees

    /// The view as it is, half a millimetre further, turned by half a pixel, and by one.
    static void Four(TourFloorMirror floor, Camera eye, Vector3 at, Vector3 look, string name)
    {
        for (int f = 0; f < 4; f++)
        {
            eye.transform.rotation = Quaternion.Euler(look.x, look.y + (f > 1 ? (f - 1) * 0.5f * Pixel : 0f), 0f);
            eye.transform.position = at + (f == 1 ? eye.transform.forward * 0.0005f : Vector3.zero);
            Shot(floor, eye, name + "_" + f);
        }
    }

    static void Shot(TourFloorMirror floor, Camera eye, string name)
    {
        const BindingFlags hidden = BindingFlags.NonPublic | BindingFlags.Instance;
        if (floor != null) typeof(TourFloorMirror).GetMethod("LateUpdate", hidden).Invoke(floor, null);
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
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        string signs = "";
        foreach (string hall in ShowroomBuild.Halls)
        {
            bool tour = Spots.TryGetValue(hall, out Vector3[] spots);
            EditorSceneManager.OpenScene((tour ? "Assets/ShowroomTour/Scenes/" : "Assets/Scenes/") + hall + ".unity");
            if (!tour)
            {
                string file = AssetDatabase.FindAssets(hall + "_Data").Select(AssetDatabase.GUIDToAssetPath).First(p => p.EndsWith(".json"));
                spots = JsonUtility.FromJson<Data>(File.ReadAllText(file)).shots.Select(s => new Vector3(s.from[0], 0f, s.from[2])).Distinct().Take(4).ToArray();
            }
            target = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 };
            read = new Texture2D(W, H, TextureFormat.RGB24, false);
            foreach (var c in Object.FindObjectsByType<Canvas>(FindObjectsSortMode.None)) c.enabled = false;
            foreach (var r in Object.FindObjectsByType<TourDoor>(FindObjectsSortMode.None).SelectMany(d => d.GetComponentsInChildren<Renderer>())) r.enabled = false;
            var floor = Object.FindFirstObjectByType<TourFloorMirror>();
            Camera eye = floor != null ? floor.eye : Camera.main;
            eye.targetTexture = target;
            eye.aspect = (float)W / H;
            eye.fieldOfView = Fov;
            for (int s = 0; s < spots.Length; s++)
                for (int y = 0; y < 8; y++)
                    Four(floor, eye, spots[s] + Vector3.up * TourPlayer.EyeHeight, new Vector3(8f, y * 45f, 0f), hall + "_" + s + "_" + y);

            // signs with solid letters: 5 m in front of the wall and 7 m to the side, or as far as the hall goes
            Bounds room = new Bounds(eye.transform.position, Vector3.zero);
            foreach (var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(r => r.name.StartsWith("Hall_"))) room.Encapsulate(r.bounds);
            foreach (Vector3 s in spots) room.Encapsulate(s);
            foreach (var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(r => r.name.StartsWith("Sign_")).OrderBy(r => r.name))
            {
                Bounds b = r.bounds;
                Vector3 wall = b.size.x < b.size.z ? Vector3.right : Vector3.forward, along = new Vector3(wall.z, 0f, wall.x);
                if (Vector3.Dot(room.center - b.center, wall) < 0f) wall = -wall;
                if (Vector3.Dot(room.center - b.center, along) < 0f) along = -along;
                Vector3 at = b.center + wall * 5f + along * 7f;
                at = new Vector3(Mathf.Clamp(at.x, room.min.x + 1f, room.max.x - 1f), TourPlayer.EyeHeight, Mathf.Clamp(at.z, room.min.z + 1f, room.max.z - 1f));
                Vector3 look = Quaternion.LookRotation(b.center - at).eulerAngles;
                Four(floor, eye, at, look, hall + "_" + r.name);
                eye.transform.SetPositionAndRotation(at, Quaternion.Euler(look));
                Vector3 flat = Vector3.Scale(b.extents, along), up = Vector3.up * b.extents.y;
                signs += hall + "_" + r.name;
                foreach (Vector3 corner in new[] { -flat + up, flat + up, flat - up, -flat - up })
                {
                    Vector3 p = eye.WorldToViewportPoint(b.center + wall * Mathf.Abs(Vector3.Dot(b.extents, wall)) + corner);
                    signs += " " + p.x * W + " " + (1f - p.y) * H;
                }
                signs += "\n";
            }
            if (!tour) { eye.targetTexture = null; continue; }

            // the floor in front of the visitor, with and without what it mirrors
            eye.transform.SetPositionAndRotation(new Vector3(0, TourPlayer.EyeHeight, hall == "GalleryHall" ? -12f : -4.5f), Quaternion.Euler(18f, 0f, 0f));
            Shot(floor, eye, hall + "_floor");
            typeof(TourFloorMirror).GetMethod("OnDisable", hidden).Invoke(floor, null);
            eye.targetTexture = null;
        }
        File.WriteAllText("Out/flicker/signs.txt", signs);
        Debug.Log("PICTURES OK, for the flicker test");
        EditorApplication.Exit(0);
    }
}
