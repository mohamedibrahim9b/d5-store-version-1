// First person visitor: walks with the round stick or by zooming, looks with a drag, enters doors with a tap.
using UnityEngine;

namespace ShowroomTour
{
    [RequireComponent(typeof(CharacterController))]
    public class TourPlayer : MonoBehaviour
    {
        public const float EyeHeight = 1.62f;
        const float LookDegrees = 95f;          // turn for a drag across the short side of the screen
        const float DoorReach = 40f, ZoomSpeed = 5f, ZoomMax = 5f;

        public Camera eye;
        public TourStick stick;
        public float walkSpeed = 2.4f;

        CharacterController body;
        Vector3 velocity;
        float yaw, pitch;
        float zoom;                             // metres still to walk after a pinch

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
            pitch = zoom = 0f;
            Turn();
            body.enabled = true;
        }

        void Update()
        {
            // a tall screen needs a wider vertical angle to show the same hall
            eye.fieldOfView = eye.aspect >= 1f ? 60f : 76f;
            if (Locked) return;
            Vector2 move = stick != null ? stick.Value : Vector2.zero;
#if ENABLE_LEGACY_INPUT_MANAGER
            move += new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical"));
#endif
            move = Vector2.ClampMagnitude(move, 1f);
            Vector3 wanted = Quaternion.Euler(0f, yaw, 0f) * new Vector3(move.x, 0f, move.y) * walkSpeed;
            velocity = Vector3.Lerp(velocity, wanted, 1f - Mathf.Exp(-10f * Time.deltaTime));
            float glide = Mathf.Clamp(zoom * (1f - Mathf.Exp(-7f * Time.deltaTime)), -ZoomSpeed * Time.deltaTime, ZoomSpeed * Time.deltaTime);
            zoom -= glide;
            body.Move((velocity + Vector3.down * 3f) * Time.deltaTime + Quaternion.Euler(0f, yaw, 0f) * Vector3.forward * glide);
        }

        // Zooming in walks forward and zooming out walks back, so the walls and doors still stop the visitor.
        public void Zoom(float metres)
        {
            if (!Locked) zoom = Mathf.Clamp(zoom + metres, -ZoomMax, ZoomMax);
        }

        public void Look(Vector2 pixels)
        {
            if (Locked) return;
            float k = LookDegrees / Mathf.Min(Screen.width, Screen.height);
            yaw -= pixels.x * k;                  // the hall follows the finger
            pitch = Mathf.Clamp(pitch + pixels.y * k, -55f, 60f);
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
