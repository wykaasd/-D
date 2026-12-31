#if UNITY_EDITOR
using UnityEngine;

// The batch editor cannot use WaitForEndOfFrame. Capture after both the
// camera and the driver's IK (order 100) have followed the current car pose.
[DefaultExecutionOrder(500)]
public sealed class BoardingCapturePass : MonoBehaviour
{
    public System.Action NextFrame;
    void LateUpdate()
    {
        var shot=NextFrame;
        NextFrame=null;
        shot?.Invoke();
    }
}
#endif
