#ifndef SANROKU_CABIN_LIGHT
#define SANROKU_CABIN_LIGHT
float4x4 _CabWorldToLocal;
float4 _CabLeftPalm, _CabRightPalm;

float3 CabPoint(float3 p) { return mul(_CabWorldToLocal,float4(p,1)).xyz; }
float3 CabDirection(float3 d) { return mul((float3x3)_CabWorldToLocal,d); }

// The wheel is inclined twenty degrees. Its shadow stays attached to the
// fingers as they curl round the rim, including when they slide or let go.
float WheelShade(float3 p)
{
    float3 delta=p-float3(.345,.590,.152);
    const float3 axis=float3(0,.3420201,-.9396926);
    float depth=dot(axis,delta);
    float ring=length(delta-depth*axis)-.163;
    return 1-smoothstep(.014,.049,length(float2(ring,depth)));
}

// A fine, surface-locked pressed pattern. Fade out the two frequencies
// separately below their pixel footprint to avoid shimmer in motion.
float CabNoise(float3 p)
{
    p=frac(p*float3(.1031,.1030,.0973));
    p+=dot(p,p.yxz+33.33);
    return frac((p.x+p.y)*p.z);
}
float Leather(float3 p)
{
    float3 grid=p*float3(497,547,523);
    grid+=.41*grid.yzx-.23*grid.zxy;
    grid+=.29*sin(grid.zxy*1.52);
    float footprint=length(fwidth(grid));
    float a=(CabNoise(floor(grid))-.5)*(1-smoothstep(.43,1.58,footprint));
    float b=(CabNoise(floor(grid*2.48))-.5)*(1-smoothstep(.16,.68,footprint));
    return .46*a+.43*b;
}

// Soft edged daylight coming through the windscreen. Project the aperture
// in car space so it stays aligned with the dash on slopes and in a turn.
float WindowLight(float3 p)
{
    float cutoff=p.y+.39*p.z-.16*p.x;
    float aperture=smoothstep(.636,.707,cutoff);
    float pillar=smoothstep(-.37,-.315,p.x+.54*p.z);
    return aperture*pillar;
}

float3 CabinPaint(float3 world,float3 normal,float3 eye,float3 base,float4 finish,
                  float glow,float occlusion,Light sun)
{
    float3 p=CabPoint(world), n=CabDirection(normal), v=CabDirection(eye);
    float3 r=reflect(-v,n);
    float grazing=1-saturate(dot(n,v));
    float edge=grazing*grazing*grazing;
    float sky=saturate(.51+.49*n.y);
    float side=smoothstep(.22,.83,abs(p.x));
    float opening=smoothstep(.09,.78,p.y+.17*side);
    float daylight=.26+.74*opening;
    float3 key=normalize(float3(-.42,.81,.41));
    float lift=dot(n,key);
    float wrap=saturate(.28+.72*lift);
    float sunlit=smoothstep(-.03,.12,dot(normal,sun.direction))*sun.shadowAttenuation;
    float lightPool=WindowLight(p);
    // Blue skylight under the brow and a warmer plane along the window.
    float3 indirect=lerp(float3(.26,.237,.278),float3(.65,.734,.94),sky);
    float3 warm=float3(1,.808,.55)*(.23*wrap+.16*smoothstep(.41,.54,lift)+.36*sunlit);
    float3 reflected=lerp(float3(.057,.042,.038),float3(.23,.32,.45),smoothstep(.02,.62,r.y));
    float window=smoothstep(.15,.58,r.y)*(1-smoothstep(.72,.94,r.y));
    float glint=smoothstep(.955,.998,dot(r,normalize(float3(-.63,.62,.47))));
    float soft=smoothstep(.17,.98,r.y);
    float belt=smoothstep(.04,.125,r.y)-smoothstep(.36,.43,r.y);
    float3 material=base*(indirect+warm);
    float pool=lightPool*smoothstep(.07,.85,n.y+.23*n.x);
    material+=pool*(base*float3(.49,.414,.28)+finish.y*float3(.047,.041,.030));
    material+=finish.y*float3(.023,.031,.05)*smoothstep(.26,.85,n.y)*
              smoothstep(.365,.65,p.z)*(.6+.4*side);
    // Use object axes for the grain so it rotates with the wheel and doors.
    float3 objectPoint=TransformWorldToObject(world)*length(TransformObjectToWorldDir(float3(1,0,0),false));
    float grain=Leather(objectPoint)*finish.x;
    float highlight=(.011*window+.023*soft+.038*edge+.046*glint)*finish.y;
    material+=float3(.84,.91,1.12)*highlight*(1+grain*.76);
    material+=float3(1,.78,.51)*finish.y*(.012*sunlit*edge+.007*smoothstep(.82,.97,lift));
    float streak=1-smoothstep(.012,.19,abs(r.x+.41*r.y+.06));
    material+=finish.z*(reflected*(.25+.40*edge)+float3(.87,.93,1)*(.095*belt+.23*glint+.05*streak));
    material*=1+grain*.27;
    float glassBand=1-smoothstep(.008,.058,abs(p.y+.27*p.x-.728));
    material+=finish.w*float3(.012,.018,.028)*(.24+.76*glassBand);
    float left=_CabLeftPalm.w*(1-smoothstep(.032,.088,distance(_CabLeftPalm.xyz,world)));
    float right=_CabRightPalm.w*(1-smoothstep(.032,.088,distance(_CabRightPalm.xyz,world)));
    float palms=max(left,right);
    material*=daylight*clamp(occlusion,.24,1)*(1-.66*palms);
    return material+base*glow;
}

float3 DrivingSkin(float3 world,float3 normal,float3 eye,float3 pigment,float strap,float direct)
{
    float3 n=CabDirection(normal);
    float3 p=CabPoint(world);
    float3 v=CabDirection(eye);
    float exposure=smoothstep(.35,.73,p.y);
    float key=dot(n,normalize(float3(-.41,.805,.43)));
    float face=saturate(key*.61+.48);
    float light=.50*face+.27*smoothstep(-.15,.06,key)+.23*smoothstep(.38,.91,key);
    float3 tone=lerp(float3(.399,.277,.314),float3(.954,.905,.865),light);
    float edge=pow(1-saturate(dot(n,v)),3);
    float glint=pow(saturate(dot(n,normalize(v+float3(-.54,.82,.23)))),24);
    float shade=WheelShade(p);
    float3 color=pigment*tone*(.72+.19*exposure)+pigment*float3(.09,.077,.065)*direct;
    color+=WindowLight(p)*max(n.y,0)*float3(.096,.078,.055);
    color+=float3(.096,.069,.046)*glint*exposure;
    color+=float3(.124,.082,.056)*edge*smoothstep(.06,.76,n.y);
    color+=float3(.012,.011,.023)*saturate(-n.y);
    return color*(1-.32*strap)*(1-float3(.46,.56,.55)*shade);
}
#endif
