// First person visitor: walks with the round stick or by zooming, looks with a drag, enters doors with a tap.
using UnityEngine;

namespace ShowroomTour
{
    [RequireComponent(typeof(CharacterController))]
    public class TourPlayer : MonoBehaviour
    {
        public const float EyeHeight = 1.62f;
        const float LookGain = 1.25f;           // 1 = the hall moves exactly as far as the finger
        const float DoorReach = 40f, GlideSpeed = 5f, GlideMax = 5f;
        const float SpeedUp = 10f, SlowDown = 30f;  // how fast the walk follows the stick, and how fast it stops when the stick is let go

        public Camera eye;
        public TourStick stick;
        public float walkSpeed = 2.4f;

        CharacterController body;
        Vector3 velocity;
        float yaw, pitch;
        float pinch;                            // metres the fingers asked for since the last frame: walked at once, nothing is left over
        float glide;                            // metres still to walk after a notch of the mouse wheel

        public bool Locked { get; set; }

        void Awake()
        {
            body = GetComponent<CharacterController>();
            yaw = transform.eulerAngles.y;
        }

        void Start()
        {
            foreach (TourDoor door in FindObjectsByType<TourDoor>(FindObjectsSortMode.None))
                if (door.spawn != null && door.targetScene == TourState.CameFrom) Place(door.spawn);
        }

        void Place(Transform at)
        {
            body.enabled = false;
            transform.position = at.position;
            yaw = at.eulerAngles.y;
            pitch = pinch = glide = 0f;
            Turn();
            body.enabled = true;
        }

        void Update()
        {
            // a tall screen needs a wider vertical angle to show the same hall
            eye.fieldOfView = 76f;                                     // the same angle in landscape and upright
            if (Locked) return;
            Vector2 move = stick != null ? stick.Value : Vector2.zero;
#if ENABLE_LEGACY_INPUT_MANAGER
            move += new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical"));
#endif
            move = Vector2.ClampMagnitude(move, 1f);
            Vector3 wanted = Quaternion.Euler(0f, yaw, 0f) * new Vector3(move.x, 0f, move.y) * walkSpeed;
            velocity = Vector3.Lerp(velocity, wanted, 1f - Mathf.Exp(-(move == Vector2.zero ? SlowDown : SpeedUp) * Time.deltaTime));
            float wheel = Mathf.Clamp(glide * (1f - Mathf.Exp(-7f * Time.deltaTime)), -GlideSpeed * Time.deltaTime, GlideSpeed * Time.deltaTime);
            glide -= wheel;
            body.Move((velocity + Vector3.down * 3f) * Time.deltaTime + Quaternion.Euler(0f, yaw, 0f) * Vector3.forward * (wheel + pinch));
            pinch = 0f;
        }

        // Zooming in walks forward and zooming out walks back, so the walls and doors still stop the visitor.
        // Fingers: the visitor moves only while they move, and stands still the moment they do.
        public void Pinch(float metres)
        {
            if (!Locked) { pinch += metres; glide = 0f; }      // a zoom stops any wheel walk that is still going
        }

        public void Wheel(float metres)
        {
            if (!Locked) glide = Mathf.Clamp(glide + metres, -GlideMax, GlideMax);
        }

        public void Look(Vector2 pixels)
        {
            if (Locked) return;
            float k = LookGain * 2f * Mathf.Tan(eye.fieldOfView * Mathf.Deg2Rad / 2f) / Screen.height * Mathf.Rad2Deg;
            yaw += pixels.x * k;                  // the view goes where the finger goes: right is right, up is up
            pitch = Mathf.Clamp(pitch - pixels.y * k, -55f, 60f);
            Turn();
        }

        public void Tap(Vector2 screen)
        {
            if (Locked) return;
            if (Physics.Raycast(eye.ScreenPointToRay(screen), out RaycastHit hit, DoorReach, ~0, QueryTriggerInteraction.Collide) &&
                hit.collider.TryGetComponent(out TourDoor door))
                door.Enter(this);
        }

        // Short walk towards a door while it opens.
        public void Approach(Vector3 stop, Vector3 lookAt, float dt)
        {
            Vector3 step = stop - transform.position;
            step.y = 0f;
            body.Move(Vector3.ClampMagnitude(step, walkSpeed * 1.2f * dt) + Vector3.down * 3f * dt);
            Vector3 to = lookAt - eye.transform.position;
            float k = 1f - Mathf.Exp(-5f * dt);
            yaw = Mathf.LerpAngle(yaw, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, k);
            pitch = Mathf.Lerp(pitch, 0f, k);
            Turn();
        }

        void Turn()
        {
            transform.rotation = Quaternion.Euler(0f, yaw, 0f);
            eye.transform.localRotation = Quaternion.Euler(pitch, 0f, 0f);
        }
    }
}
