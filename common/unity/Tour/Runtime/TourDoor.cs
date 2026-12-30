// A door the visitor can press. +Z of this transform points out of the wall, into the hall.
using System.Collections;
using UnityEngine;

namespace ShowroomTour
{
    public class TourDoor : MonoBehaviour
    {
        const float SwingAngle = 26f, SwingTime = 0.9f;
        static readonly int Press = Shader.PropertyToID("_Press");

        public string targetScene;
        public Transform spawn;                 // where a visitor who comes back through this door stands
        public Transform[] leaves;              // may be empty: some doors are part of the wall mesh
        public Renderer hologram, label;
        public GameObject lightBehind;          // seen through the opening leaves

        public void Enter(TourPlayer player)
        {
            if (!TourState.Busy && !player.Locked) StartCoroutine(Open(player));
        }

        IEnumerator Open(TourPlayer player)
        {
            player.Locked = true;
            if (lightBehind != null) lightBehind.SetActive(true);
            foreach (Transform leaf in leaves)
                foreach (Collider c in leaf.GetComponents<Collider>()) c.enabled = false;
            // each leaf turns on its own hinge, towards the visitor
            var turn = new float[leaves.Length];
            for (int i = 0; i < leaves.Length; i++)
            {
                Vector3 arm = transform.position - leaves[i].position;
                arm.y = 0f;
                turn[i] = Vector3.Dot(Vector3.Cross(Vector3.up, arm), transform.forward) > 0f ? 1f : -1f;
            }
            Vector3 stop = transform.position + transform.forward * 1.9f;
            float last = 0f;
            bool leaving = false;
            for (float t = 0f; t < 1f; t += Time.deltaTime / SwingTime)
            {
                float s = Mathf.SmoothStep(0f, 1f, t);
                for (int i = 0; i < leaves.Length; i++)
                    leaves[i].RotateAround(leaves[i].position, Vector3.up, turn[i] * SwingAngle * (s - last));
                last = s;
                hologram.material.SetFloat(Press, s);
                if (s > 0.35f) label.enabled = false;
                player.Approach(stop, transform.position + Vector3.up * TourPlayer.EyeHeight, Time.deltaTime);
                if (!leaving && t > 0.45f) { leaving = true; TourState.Go(targetScene); }
                yield return null;
            }
            if (!leaving) TourState.Go(targetScene);
            yield return null;
            if (!TourState.Busy) player.Locked = false;          // the scene was missing
        }
    }
}
