// The small round stick at the bottom left: a marble disc in a gold ring.
using UnityEngine;
using UnityEngine.EventSystems;

namespace ShowroomTour
{
    public class TourStick : MonoBehaviour, IPointerDownHandler, IDragHandler, IPointerUpHandler
    {
        const float DeadZone = 0.12f;
        public RectTransform knob;
        int finger = int.MinValue;

        public Vector2 Value { get; private set; }

        public void OnPointerDown(PointerEventData e)
        {
            if (finger != int.MinValue) return;
            finger = e.pointerId;
            Move(e);
        }

        public void OnDrag(PointerEventData e) { if (e.pointerId == finger) Move(e); }

        public void OnPointerUp(PointerEventData e) { if (e.pointerId == finger) Release(); }

        void OnDisable() { Release(); }

        void Move(PointerEventData e)
        {
            var rect = (RectTransform)transform;
            RectTransformUtility.ScreenPointToLocalPointInRectangle(rect, e.position, e.pressEventCamera, out Vector2 p);
            p -= rect.rect.center;
            float reach = (rect.rect.width - knob.rect.width) * 0.5f;
            Vector2 v = Vector2.ClampMagnitude(p / reach, 1f);
            knob.anchoredPosition = v * reach;
            Value = v.magnitude < DeadZone ? Vector2.zero : v;
        }

        void Release()
        {
            finger = int.MinValue;
            Value = Vector2.zero;
            if (knob != null) knob.anchoredPosition = Vector2.zero;
        }
    }
}
