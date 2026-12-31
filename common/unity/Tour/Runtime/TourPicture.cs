// Hands the look of the hall to the Showroom shaders, so the camera needs no bright picture, glow or colour passes (see ShowroomPicture.hlsl).
using UnityEngine;

namespace ShowroomTour
{
    [ExecuteAlways]
    public class TourPicture : MonoBehaviour
    {
        static readonly int Table = Shader.PropertyToID("_ShowroomTable"), Size = Shader.PropertyToID("_ShowroomTableSize");
        static TourPicture current;             // while a hall is loaded, two of them live for a moment

        public Texture3D table;                 // made by ShowroomPictureTable.cs

        void OnEnable()
        {
            if (table == null) return;
            current = this;
            Shader.SetGlobalTexture(Table, table);
            Shader.SetGlobalVector(Size, new Vector4(table.width, 0f, 0f, 0f));
        }

        void OnDisable()
        {
            if (current != this) return;
            current = null;
            Shader.SetGlobalVector(Size, Vector4.zero);
        }
    }
}
