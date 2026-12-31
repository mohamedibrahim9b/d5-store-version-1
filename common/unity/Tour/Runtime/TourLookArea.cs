// Invisible, full screen, behind the stick: one finger looks around, two fingers zoom to walk, a tap presses a door.
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;

namespace ShowroomTour
{
    public class TourLookArea : MonoBehaviour, IPointerDownHandler, IDragHandler, IPointerUpHandler, IPointerClickHandler, IScrollHandler
    {
        const float PinchMetres = 7f;           // walk for a pinch as long as the short side of the screen
        const float WheelMetres = 0.7f;         // walk for one notch of a mouse wheel
        const float FirstStep = 0.012f;         // part of the short side of the screen

        public TourPlayer player;
        readonly Dictionary<int, Vector2> fingers = new Dictionary<int, Vector2>();
        bool moving;                            // false until the first step of a drag
        bool pinched;                           // stays true until every finger is up, so a pinch never turns into a tap or a jump
        float lastPinch = -10f;                 // when the fingers last zoomed

        public void OnPointerDown(PointerEventData e)
        {
            if (fingers.Count == 0) pinched = moving = false;
            fingers[e.pointerId] = e.position;
            if (fingers.Count > 1) pinched = true;
        }

        public void OnDrag(PointerEventData e)
        {
            if (!fingers.ContainsKey(e.pointerId)) return;
            float before = Spread();
            fingers[e.pointerId] = e.position;
            if (fingers.Count == 2) { lastPinch = Time.unscaledTime; player.Pinch((Spread() - before) / Mathf.Min(Screen.width, Screen.height) * PinchMetres); }
            else if (!pinched)
            {
                // A phone keeps the first bit of a drag to itself, in case it is a tap, and then hands it over in one piece: no jump
                player.Look(moving ? e.delta : Vector2.ClampMagnitude(e.delta, FirstStep * Mathf.Min(Screen.width, Screen.height)));
                moving = true;
            }
        }

        public void OnPointerUp(PointerEventData e) { fingers.Remove(e.pointerId); }

        public void OnPointerClick(PointerEventData e) { if (!e.dragging && !pinched) player.Tap(e.position); }

        // A browser can turn the end of a two-finger zoom into wheel notches, and those walked the visitor back after the fingers were up.
        // So a wheel notch is ignored while fingers are down and for a moment after the zoom.
        public void OnScroll(PointerEventData e)
        {
            if (fingers.Count > 0 || pinched || Time.unscaledTime - lastPinch < 1f) return;
            player.Wheel(Mathf.Clamp(e.scrollDelta.y, -1f, 1f) * WheelMetres);
        }

        void OnDisable() { fingers.Clear(); }

        float Spread()
        {
            if (fingers.Count != 2) return 0f;
            Vector2 first = Vector2.zero, second = Vector2.zero;
            foreach (Vector2 p in fingers.Values) { first = second; second = p; }
            return Vector2.Distance(first, second);
        }
    }
}
