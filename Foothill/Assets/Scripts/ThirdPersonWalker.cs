using UnityEngine;

[RequireComponent(typeof(CharacterController))]
public sealed class ThirdPersonWalker : MonoBehaviour
{
    public float moveSpeed = 1.5f;
    public float jogSpeed = 3.55f;
    public float turnSpeed = 12f;
    public float gravity = -22f;
    CharacterController controller;
    Camera viewCamera;
    float verticalSpeed;

    void OnEnable() => verticalSpeed = 0;

    void Awake()
    {
        controller = GetComponent<CharacterController>();
        viewCamera = Camera.main;
    }

    void Update()
    {
        if (!controller.enabled) return;
        if (!viewCamera)
            viewCamera = Camera.main;
        Vector2 input = new Vector2(Input.GetAxis("Horizontal"), Input.GetAxis("Vertical"));
        Move(input, Input.GetKey(KeyCode.LeftShift));
    }

    public void Move(Vector2 input, bool running)
    {
        input = Vector2.ClampMagnitude(input, 1f);
        Vector3 forward = viewCamera ? viewCamera.transform.forward : Vector3.forward;
        Vector3 right = viewCamera ? viewCamera.transform.right : Vector3.right;
        forward.y = 0f;
        right.y = 0f;
        forward.Normalize();
        right.Normalize();
        Vector3 direction = forward * input.y + right * input.x;
        if (direction.sqrMagnitude > .01f)
        {
            Quaternion targetRotation = Quaternion.LookRotation(direction, Vector3.up);
            var smoothed = Quaternion.Slerp(transform.rotation, targetRotation, 1f - Mathf.Exp(-turnSpeed * Time.deltaTime));
            transform.rotation = Quaternion.RotateTowards(transform.rotation,smoothed,Time.deltaTime*(running ? 480 : 560));
        }
        if (controller.isGrounded && verticalSpeed < 0f)
            verticalSpeed = -2f;
        verticalSpeed += gravity * Time.deltaTime;
        float speed = running ? jogSpeed : moveSpeed;
        controller.Move((direction * speed + Vector3.up * verticalSpeed) * Time.deltaTime);
    }
}
