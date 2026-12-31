using UnityEngine;

[RequireComponent(typeof(Rigidbody))]
public sealed class ArcadeCarController : MonoBehaviour
{
    public WheelCollider frontLeft;
    public WheelCollider frontRight;
    public WheelCollider rearLeft;
    public WheelCollider rearRight;
    public Transform frontLeftVisual;
    public Transform frontRightVisual;
    public Transform rearLeftVisual;
    public Transform rearRightVisual;
    public float motorTorque = 1250f;
    public float brakeTorque = 2600f;
    public float maxSteerAngle = 31f;
    // Steering wheel degrees per degree at either front wheel. Keep the
    // continuous angle here, including the turn past 360 degrees at lock.
    public const float SteeringRatio = 12.4f;
    public float SteeringDegrees => frontLeft.steerAngle * SteeringRatio;
    public float downforce = 42f;
    public float maxSpeedKph = 160f;

    Rigidbody body;
    float throttle;
    float steering;
    float heldTurn;
    public float Gas { get; private set; }
    StreetServices services;
    Trueno vehicle;

    void Start()
    {
        services = GetComponent<StreetServices>();
    }

    void Awake()
    {
        body = GetComponent<Rigidbody>();
        body.mass = 1180f;
        body.drag = .025f;
        body.angularDrag = .55f;
        body.interpolation = RigidbodyInterpolation.Interpolate;
        body.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
        var chassis = GetComponent<BoxCollider>();
        if (chassis) chassis.center = new Vector3(0f, .47f, 0f);
        body.centerOfMass = new Vector3(0f, .33f, .08f);
        ConfigureWheel(frontLeft);
        ConfigureWheel(frontRight);
        ConfigureWheel(rearLeft);
        ConfigureWheel(rearRight);
        if (!TryGetComponent(out vehicle)) vehicle = gameObject.AddComponent<Trueno>();
    }

    void Update()
    {
        throttle = Input.GetAxis("Vertical");
        // Apply steering once in the physics step, without the legacy
        // keyboard ramp and its snap to zero on a change of direction.
        steering = Input.GetAxisRaw("Horizontal");
        if (Input.GetKeyDown(KeyCode.R))
            ResetVehicle();
        UpdateWheelVisual(frontLeft, frontLeftVisual);
        UpdateWheelVisual(frontRight, frontRightVisual);
        UpdateWheelVisual(rearLeft, rearLeftVisual);
        UpdateWheelVisual(rearRight, rearRightVisual);
    }

    void FixedUpdate()
    {
        if (!frontLeft || !frontRight || !rearLeft || !rearRight)
            return;

        if (vehicle.Fittings != null && !vehicle.Fittings.ReadyToDrive)
        {
            if (Mathf.Abs(throttle)>.05f) vehicle.Fittings.ShutDoors();
            ApplyDrive(0, steering, true);
        }
        else ApplyDrive(throttle, steering, Input.GetKey(KeyCode.Space));
    }

    public void ApplyDrive(float throttle, float steering, bool brake)
    {
        if (services && !services.HasFuel) throttle = 0;
        float speedKph = body.velocity.magnitude * 3.6f;
        float forwardSpeed = Vector3.Dot(body.velocity, transform.forward);
        float driveTorque = speedKph < maxSpeedKph || throttle < 0f ? throttle * motorTorque : 0f;
        float braking = brake ? brakeTorque : 0f;
        if (Mathf.Abs(throttle) < .05f && Mathf.Abs(forwardSpeed) > .5f)
            braking = Mathf.Max(braking, 180f);
        if (Mathf.Sign(throttle) != Mathf.Sign(forwardSpeed) && Mathf.Abs(forwardSpeed) > 2f)
            braking = brakeTorque;
        Gas = braking>0 ? 0 : Mathf.Abs(throttle);

        StepSteering(steering,speedKph);
        rearLeft.motorTorque = braking > 0 ? 0 : driveTorque;
        rearRight.motorTorque = rearLeft.motorTorque;
        frontLeft.brakeTorque = braking;
        frontRight.brakeTorque = braking;
        rearLeft.brakeTorque = braking;
        rearRight.brakeTorque = braking;
        body.AddForce(-transform.up * downforce * body.velocity.sqrMagnitude * .01f, ForceMode.Force);
    }

    void StepSteering(float input,float speedKph)
    {
        float lockAngle = maxSteerAngle * SteeringRatio;
        float target = Mathf.Clamp(input,-1,1) * lockAngle;
        float angle = SteeringDegrees;
        bool unwind = angle * (target-angle) < 0;
        // A tap corrects the line immediately. Ease the steering through
        // hand-offs and into the stop. High speed reduces the rate only,
        // never the physical ratio or available lock.
        float t = Mathf.Abs(angle);
        float transfer = Mathf.SmoothStep(0,1,Mathf.InverseLerp(75,133,t));
        float stop = Mathf.SmoothStep(0,1,Mathf.InverseLerp(lockAngle-40,lockAngle,t));
        float rate = unwind ? Mathf.Lerp(354,248,transfer) : Mathf.Lerp(292,238,transfer)-42*stop;
        float fast = Mathf.SmoothStep(0,1,Mathf.InverseLerp(22,110,speedKph));
        rate *= Mathf.Lerp(1,unwind ? .85f : .49f,fast);
        // After holding a partial lock the driver has put the free hand
        // back on the rim. Ease back into motion so it can lift off again.
        bool paused = t>120 && t<lockAngle-1 && Mathf.Abs(target-angle)<.01f;
        heldTurn = Mathf.MoveTowards(heldTurn,paused ? 1 : 0,Time.fixedDeltaTime/.34f);
        rate *= 1-.76f*Mathf.SmoothStep(0,1,heldTurn);
        float next = Mathf.MoveTowards(angle,target,rate * Time.fixedDeltaTime);
        frontLeft.steerAngle = frontRight.steerAngle = next / SteeringRatio;
    }

    public void Park()
    {
        throttle = steering = 0;
        // Preserve the actual rack position while the driver gets out.
        if (!body.isKinematic) ApplyDrive(0,frontLeft.steerAngle / Mathf.Max(.001f,maxSteerAngle),true);
        enabled = false;
        if (!body.isKinematic)
        {
            body.velocity = body.angularVelocity = Vector3.zero;
            body.isKinematic = true;
        }
    }

    void ConfigureWheel(WheelCollider wheel)
    {
        if (!wheel)
            return;
        wheel.mass = 22f;
        wheel.radius = .34f;
        wheel.suspensionDistance = .24f;
        wheel.forceAppPointDistance = .12f;
        JointSpring spring = wheel.suspensionSpring;
        spring.spring = 38000f;
        spring.damper = 4200f;
        spring.targetPosition = .48f;
        wheel.suspensionSpring = spring;
        WheelFrictionCurve forward = wheel.forwardFriction;
        forward.stiffness = 1.45f;
        wheel.forwardFriction = forward;
        WheelFrictionCurve sideways = wheel.sidewaysFriction;
        sideways.stiffness = 1.65f;
        wheel.sidewaysFriction = sideways;
    }

    static void UpdateWheelVisual(WheelCollider wheel, Transform visual)
    {
        if (!wheel || !visual)
            return;
        wheel.GetWorldPose(out Vector3 position, out Quaternion rotation);
        visual.localScale = new Vector3(wheel.radius * 2f, .12f, wheel.radius * 2f);
        visual.SetPositionAndRotation(position, rotation * Quaternion.Euler(0f, 0f, 90f));
    }

    void ResetVehicle()
    {
        body.velocity = Vector3.zero;
        body.angularVelocity = Vector3.zero;
        transform.position += Vector3.up * 1.25f;
        transform.rotation = Quaternion.Euler(0f, transform.eulerAngles.y, 0f);
    }
}
