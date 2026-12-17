/* C-Gate home hero: the racing yard in 3D (source: tools/yard_hero). Includes three.js (MIT License, Copyright 2010-2024 three.js authors, threejs.org). */
(()=>{var Xg=Object.defineProperty;var Yg=(s,t)=>{for(var e in t)Xg(s,e,{get:t[e],enumerable:!0})};var Ye={};Yg(Ye,{ACESFilmicToneMapping:()=>bh,AddEquation:()=>xn,AddOperation:()=>J0,AdditiveAnimationBlendMode:()=>Mf,AdditiveBlending:()=>ta,AgXToneMapping:()=>Sh,AlphaFormat:()=>mf,AlwaysCompare:()=>fm,AlwaysDepth:()=>Xl,AlwaysStencilFunc:()=>Xu,AmbientLight:()=>lh,AnimationAction:()=>xh,AnimationClip:()=>dr,AnimationLoader:()=>yd,AnimationMixer:()=>Fd,AnimationObjectGroup:()=>Od,AnimationUtils:()=>wb,ArcCurve:()=>Hc,ArrayCamera:()=>Rc,ArrowHelper:()=>of,AttachedBindMode:()=>Wu,Audio:()=>mh,AudioAnalyser:()=>Ud,AudioContext:()=>Da,AudioListener:()=>Dd,AudioLoader:()=>Pd,AxesHelper:()=>af,BackSide:()=>hn,BasicDepthPacking:()=>sm,BasicShadowMap:()=>Jg,BatchedMesh:()=>Oc,Bone:()=>ga,BooleanKeyframeTrack:()=>Ji,Box2:()=>Yd,Box3:()=>un,Box3Helper:()=>sf,BoxGeometry:()=>Pe,BoxHelper:()=>nf,BufferAttribute:()=>pe,BufferGeometry:()=>$t,BufferGeometryLoader:()=>ph,ByteType:()=>df,Cache:()=>zi,Camera:()=>Qr,CameraHelper:()=>ef,CanvasTexture:()=>jn,CapsuleGeometry:()=>eo,CatmullRomCurve3:()=>ri,CineonToneMapping:()=>Mh,CircleGeometry:()=>_s,ClampToEdgeWrapping:()=>qn,Clock:()=>bs,Color:()=>Mt,ColorKeyframeTrack:()=>Ra,ColorManagement:()=>fe,CompressedArrayTexture:()=>pd,CompressedCubeTexture:()=>md,CompressedTexture:()=>$r,CompressedTextureLoader:()=>Md,ConeGeometry:()=>ys,ConstantAlphaFactor:()=>Y0,ConstantColorFactor:()=>W0,Controls:()=>La,CubeCamera:()=>wc,CubeReflectionMapping:()=>Vi,CubeRefractionMapping:()=>xs,CubeTexture:()=>tr,CubeTextureLoader:()=>bd,CubeUVReflectionMapping:()=>co,CubicBezierCurve:()=>va,CubicBezierCurve3:()=>Vc,CubicInterpolant:()=>sh,CullFaceBack:()=>Hu,CullFaceFront:()=>U0,CullFaceFrontBack:()=>Zg,CullFaceNone:()=>L0,Curve:()=>Hn,CurvePath:()=>Xc,CustomBlending:()=>ao,CustomToneMapping:()=>K0,CylinderGeometry:()=>Ne,Cylindrical:()=>Wd,Data3DTexture:()=>ca,DataArrayTexture:()=>Jr,DataTexture:()=>vn,DataTextureLoader:()=>Sd,DataUtils:()=>iv,DecrementStencilOp:()=>ox,DecrementWrapStencilOp:()=>lx,DefaultLoadingManager:()=>Pm,DepthFormat:()=>js,DepthStencilFormat:()=>Xi,DepthTexture:()=>ir,DetachedBindMode:()=>j0,DirectionalLight:()=>pr,DirectionalLightHelper:()=>tf,DiscreteInterpolant:()=>rh,DodecahedronGeometry:()=>Yc,DoubleSide:()=>tn,DstAlphaFactor:()=>Na,DstColorFactor:()=>Oa,DynamicCopyUsage:()=>Sx,DynamicDrawUsage:()=>xx,DynamicReadUsage:()=>yx,EdgesGeometry:()=>qc,EllipseCurve:()=>to,EqualCompare:()=>cm,EqualDepth:()=>ql,EqualStencilFunc:()=>dx,EquirectangularReflectionMapping:()=>ea,EquirectangularRefractionMapping:()=>na,Euler:()=>kn,EventDispatcher:()=>Jn,ExtrudeGeometry:()=>yi,FileLoader:()=>ai,Float16BufferAttribute:()=>td,Float32BufferAttribute:()=>kt,FloatType:()=>In,Fog:()=>Pc,FogExp2:()=>Cc,FramebufferTexture:()=>fd,FrontSide:()=>si,Frustum:()=>er,GLBufferAttribute:()=>Hd,GLSL1:()=>Tx,GLSL3:()=>Yu,GreaterCompare:()=>hm,GreaterDepth:()=>Jl,GreaterEqualCompare:()=>dm,GreaterEqualDepth:()=>Zl,GreaterEqualStencilFunc:()=>gx,GreaterStencilFunc:()=>px,GridHelper:()=>Qd,Group:()=>At,HalfFloatType:()=>fn,HemisphereLight:()=>so,HemisphereLightHelper:()=>jd,IcosahedronGeometry:()=>ar,ImageBitmapLoader:()=>Cd,ImageLoader:()=>fr,ImageUtils:()=>Ec,IncrementStencilOp:()=>rx,IncrementWrapStencilOp:()=>ax,InstancedBufferAttribute:()=>Yi,InstancedBufferGeometry:()=>fh,InstancedInterleavedBuffer:()=>kd,InstancedMesh:()=>Nc,Int16BufferAttribute:()=>Qu,Int32BufferAttribute:()=>$u,Int8BufferAttribute:()=>Ju,IntType:()=>Th,InterleavedBuffer:()=>sr,InterleavedBufferAttribute:()=>vs,Interpolant:()=>lr,InterpolateDiscrete:()=>sa,InterpolateLinear:()=>Sc,InterpolateSmooth:()=>Vl,InvertStencilOp:()=>cx,KeepStencilOp:()=>Ws,KeyframeTrack:()=>Vn,LOD:()=>Dc,LatheGeometry:()=>ba,Layers:()=>Kr,LessCompare:()=>lm,LessDepth:()=>Yl,LessEqualCompare:()=>bf,LessEqualDepth:()=>$s,LessEqualStencilFunc:()=>fx,LessStencilFunc:()=>ux,Light:()=>Mi,LightProbe:()=>uh,Line:()=>_i,Line3:()=>qd,LineBasicMaterial:()=>dn,LineCurve:()=>_a,LineCurve3:()=>Gc,LineDashedMaterial:()=>ih,LineLoop:()=>zc,LineSegments:()=>Kn,LinearFilter:()=>Ve,LinearInterpolant:()=>Aa,LinearMipMapLinearFilter:()=>$g,LinearMipMapNearestFilter:()=>Qg,LinearMipmapLinearFilter:()=>fi,LinearMipmapNearestFilter:()=>Wo,LinearSRGBColorSpace:()=>Qi,LinearToneMapping:()=>_h,LinearTransfer:()=>za,Loader:()=>_n,LoaderUtils:()=>Ia,LoadingManager:()=>Ca,LoopOnce:()=>Q0,LoopPingPong:()=>tm,LoopRepeat:()=>$0,LuminanceAlphaFormat:()=>vf,LuminanceFormat:()=>xf,MOUSE:()=>Ss,Material:()=>ln,MaterialLoader:()=>dh,MathUtils:()=>Ef,Matrix2:()=>Xd,Matrix3:()=>se,Matrix4:()=>Xt,MaxEquation:()=>B0,Mesh:()=>zt,MeshBasicMaterial:()=>de,MeshDepthMaterial:()=>da,MeshDistanceMaterial:()=>fa,MeshLambertMaterial:()=>eh,MeshMatcapMaterial:()=>nh,MeshNormalMaterial:()=>io,MeshPhongMaterial:()=>$c,MeshPhysicalMaterial:()=>Qc,MeshStandardMaterial:()=>we,MeshToonMaterial:()=>th,MinEquation:()=>F0,MirroredRepeatWrapping:()=>ia,MixOperation:()=>Z0,MultiplyBlending:()=>Gu,MultiplyOperation:()=>Fa,NearestFilter:()=>je,NearestMipMapLinearFilter:()=>jg,NearestMipMapNearestFilter:()=>Kg,NearestMipmapLinearFilter:()=>kr,NearestMipmapNearestFilter:()=>uf,NeutralToneMapping:()=>lo,NeverCompare:()=>am,NeverDepth:()=>Wl,NeverStencilFunc:()=>hx,NoBlending:()=>Ke,NoColorSpace:()=>Oi,NoToneMapping:()=>ki,NormalAnimationBlendMode:()=>Ih,NormalBlending:()=>Ks,NotEqualCompare:()=>um,NotEqualDepth:()=>Kl,NotEqualStencilFunc:()=>mx,NumberKeyframeTrack:()=>cr,Object3D:()=>ye,ObjectLoader:()=>Rd,ObjectSpaceNormalMap:()=>om,OctahedronGeometry:()=>wa,OneFactor:()=>Ua,OneMinusConstantAlphaFactor:()=>q0,OneMinusConstantColorFactor:()=>X0,OneMinusDstAlphaFactor:()=>H0,OneMinusDstColorFactor:()=>V0,OneMinusSrcAlphaFactor:()=>Gl,OneMinusSrcColorFactor:()=>k0,OrthographicCamera:()=>xi,PCFShadowMap:()=>hf,PCFSoftShadowMap:()=>vh,PMREMGenerator:()=>nr,Path:()=>rr,PerspectiveCamera:()=>We,Plane:()=>Yn,PlaneGeometry:()=>Xe,PlaneHelper:()=>rf,PointLight:()=>ro,PointLightHelper:()=>Kd,Points:()=>kc,PointsMaterial:()=>xa,PolarGridHelper:()=>$d,PolyhedronGeometry:()=>Ms,PositionalAudio:()=>Ld,PropertyBinding:()=>Se,PropertyMixer:()=>gh,QuadraticBezierCurve:()=>ya,QuadraticBezierCurve3:()=>oi,Quaternion:()=>en,QuaternionKeyframeTrack:()=>hr,QuaternionLinearInterpolant:()=>oh,RED_GREEN_RGTC2_Format:()=>Mc,RED_RGTC1_Format:()=>yf,REVISION:()=>qg,RGBADepthPacking:()=>rm,RGBAFormat:()=>cn,RGBAIntegerFormat:()=>Ph,RGBA_ASTC_10x10_Format:()=>mc,RGBA_ASTC_10x5_Format:()=>dc,RGBA_ASTC_10x6_Format:()=>fc,RGBA_ASTC_10x8_Format:()=>pc,RGBA_ASTC_12x10_Format:()=>gc,RGBA_ASTC_12x12_Format:()=>xc,RGBA_ASTC_4x4_Format:()=>sc,RGBA_ASTC_5x4_Format:()=>rc,RGBA_ASTC_5x5_Format:()=>oc,RGBA_ASTC_6x5_Format:()=>ac,RGBA_ASTC_6x6_Format:()=>lc,RGBA_ASTC_8x5_Format:()=>cc,RGBA_ASTC_8x6_Format:()=>hc,RGBA_ASTC_8x8_Format:()=>uc,RGBA_BPTC_Format:()=>Jo,RGBA_ETC2_EAC_Format:()=>ic,RGBA_PVRTC_2BPPV1_Format:()=>tc,RGBA_PVRTC_4BPPV1_Format:()=>$l,RGBA_S3TC_DXT1_Format:()=>Yo,RGBA_S3TC_DXT3_Format:()=>qo,RGBA_S3TC_DXT5_Format:()=>Zo,RGBDepthPacking:()=>ex,RGBFormat:()=>gf,RGBIntegerFormat:()=>tx,RGB_BPTC_SIGNED_Format:()=>vc,RGB_BPTC_UNSIGNED_Format:()=>_c,RGB_ETC1_Format:()=>ec,RGB_ETC2_Format:()=>nc,RGB_PVRTC_2BPPV1_Format:()=>Ql,RGB_PVRTC_4BPPV1_Format:()=>jl,RGB_S3TC_DXT1_Format:()=>Xo,RGDepthPacking:()=>nx,RGFormat:()=>_f,RGIntegerFormat:()=>Ch,RawShaderMaterial:()=>no,Ray:()=>gi,Raycaster:()=>Vd,RectAreaLight:()=>ch,RedFormat:()=>Rh,RedIntegerFormat:()=>Ba,ReinhardToneMapping:()=>yh,RenderTarget:()=>Tc,RepeatWrapping:()=>Sn,ReplaceStencilOp:()=>sx,ReverseSubtractEquation:()=>O0,RingGeometry:()=>qi,SIGNED_RED_GREEN_RGTC2_Format:()=>bc,SIGNED_RED_RGTC1_Format:()=>yc,SRGBColorSpace:()=>ke,SRGBTransfer:()=>_e,Scene:()=>vi,ShaderChunk:()=>ae,ShaderLib:()=>ii,ShaderMaterial:()=>Te,ShadowMaterial:()=>jc,Shape:()=>Qe,ShapeGeometry:()=>Zi,ShapePath:()=>lf,ShapeUtils:()=>mi,ShortType:()=>ff,Skeleton:()=>Uc,SkeletonHelper:()=>Jd,SkinnedMesh:()=>Lc,Source:()=>Bi,Sphere:()=>an,SphereGeometry:()=>Be,Spherical:()=>oo,SphericalHarmonics3:()=>hh,SplineCurve:()=>Ma,SpotLight:()=>ah,SpotLightHelper:()=>Zd,Sprite:()=>Ic,SpriteMaterial:()=>ma,SrcAlphaFactor:()=>Yr,SrcAlphaSaturateFactor:()=>G0,SrcColorFactor:()=>z0,StaticCopyUsage:()=>bx,StaticDrawUsage:()=>oa,StaticReadUsage:()=>_x,StereoCamera:()=>Id,StreamCopyUsage:()=>Ex,StreamDrawUsage:()=>vx,StreamReadUsage:()=>Mx,StringKeyframeTrack:()=>Ki,SubtractEquation:()=>N0,SubtractiveBlending:()=>Vu,TOUCH:()=>Es,TangentSpaceNormalMap:()=>Ts,TetrahedronGeometry:()=>Zc,Texture:()=>$e,TextureLoader:()=>Ed,TextureUtils:()=>NM,TorusGeometry:()=>Dn,TorusKnotGeometry:()=>Jc,Triangle:()=>di,TriangleFanDrawMode:()=>im,TriangleStripDrawMode:()=>nm,TrianglesDrawMode:()=>em,TubeGeometry:()=>Ln,UVMapping:()=>Eh,Uint16BufferAttribute:()=>ha,Uint32BufferAttribute:()=>ua,Uint8BufferAttribute:()=>Ku,Uint8ClampedBufferAttribute:()=>ju,Uniform:()=>Bd,UniformsGroup:()=>zd,UniformsLib:()=>Ut,UniformsUtils:()=>En,UnsignedByteType:()=>Zn,UnsignedInt248Type:()=>Wi,UnsignedInt5999Type:()=>pf,UnsignedIntType:()=>Gi,UnsignedShort4444Type:()=>wh,UnsignedShort5551Type:()=>Ah,UnsignedShortType:()=>qr,VSMShadowMap:()=>ui,Vector2:()=>nt,Vector3:()=>w,Vector4:()=>me,VectorKeyframeTrack:()=>ur,VideoTexture:()=>dd,WebGL3DRenderTarget:()=>Zu,WebGLArrayRenderTarget:()=>qu,WebGLCoordinateSystem:()=>pi,WebGLCubeRenderTarget:()=>Ac,WebGLMultipleRenderTargets:()=>cf,WebGLRenderTarget:()=>Ue,WebGLRenderer:()=>pa,WebGLUtils:()=>Sm,WebGPUCoordinateSystem:()=>aa,WireframeGeometry:()=>Kc,WrapAroundEnding:()=>ra,ZeroCurvatureEnding:()=>qs,ZeroFactor:()=>ji,ZeroSlopeEnding:()=>Zs,ZeroStencilOp:()=>ix,createCanvasElement:()=>mm});var qg="170",Ss={LEFT:0,MIDDLE:1,RIGHT:2,ROTATE:0,DOLLY:1,PAN:2},Es={ROTATE:0,PAN:1,DOLLY_PAN:2,DOLLY_ROTATE:3},L0=0,Hu=1,U0=2,Zg=3,Jg=0,hf=1,vh=2,ui=3,si=0,hn=1,tn=2,Ke=0,Ks=1,ta=2,Vu=3,Gu=4,ao=5,xn=100,N0=101,O0=102,F0=103,B0=104,ji=200,Ua=201,z0=202,k0=203,Yr=204,Gl=205,Na=206,H0=207,Oa=208,V0=209,G0=210,W0=211,X0=212,Y0=213,q0=214,Wl=0,Xl=1,Yl=2,$s=3,ql=4,Zl=5,Jl=6,Kl=7,Fa=0,Z0=1,J0=2,ki=0,_h=1,yh=2,Mh=3,bh=4,K0=5,Sh=6,lo=7,Wu="attached",j0="detached",Eh=300,Vi=301,xs=302,ea=303,na=304,co=306,Sn=1e3,qn=1001,ia=1002,je=1003,uf=1004,Kg=1004,kr=1005,jg=1005,Ve=1006,Wo=1007,Qg=1007,fi=1008,$g=1008,Zn=1009,df=1010,ff=1011,qr=1012,Th=1013,Gi=1014,In=1015,fn=1016,wh=1017,Ah=1018,Wi=1020,pf=35902,mf=1021,gf=1022,cn=1023,xf=1024,vf=1025,js=1026,Xi=1027,Rh=1028,Ba=1029,_f=1030,Ch=1031,tx=1032,Ph=1033,Xo=33776,Yo=33777,qo=33778,Zo=33779,jl=35840,Ql=35841,$l=35842,tc=35843,ec=36196,nc=37492,ic=37496,sc=37808,rc=37809,oc=37810,ac=37811,lc=37812,cc=37813,hc=37814,uc=37815,dc=37816,fc=37817,pc=37818,mc=37819,gc=37820,xc=37821,Jo=36492,vc=36494,_c=36495,yf=36283,yc=36284,Mc=36285,bc=36286,Q0=2200,$0=2201,tm=2202,sa=2300,Sc=2301,Vl=2302,qs=2400,Zs=2401,ra=2402,Ih=2500,Mf=2501,em=0,nm=1,im=2,sm=3200,rm=3201,ex=3202,nx=3203,Ts=0,om=1,Oi="",ke="srgb",Qi="srgb-linear",za="linear",_e="srgb",ix=0,Ws=7680,sx=7681,rx=7682,ox=7683,ax=34055,lx=34056,cx=5386,hx=512,ux=513,dx=514,fx=515,px=516,mx=517,gx=518,Xu=519,am=512,lm=513,cm=514,bf=515,hm=516,um=517,dm=518,fm=519,oa=35044,xx=35048,vx=35040,_x=35045,yx=35049,Mx=35041,bx=35046,Sx=35050,Ex=35042,Tx="100",Yu="300 es",pi=2e3,aa=2001,Jn=class{addEventListener(t,e){this._listeners===void 0&&(this._listeners={});let n=this._listeners;n[t]===void 0&&(n[t]=[]),n[t].indexOf(e)===-1&&n[t].push(e)}hasEventListener(t,e){if(this._listeners===void 0)return!1;let n=this._listeners;return n[t]!==void 0&&n[t].indexOf(e)!==-1}removeEventListener(t,e){if(this._listeners===void 0)return;let i=this._listeners[t];if(i!==void 0){let r=i.indexOf(e);r!==-1&&i.splice(r,1)}}dispatchEvent(t){if(this._listeners===void 0)return;let n=this._listeners[t.type];if(n!==void 0){t.target=this;let i=n.slice(0);for(let r=0,o=i.length;r<o;r++)i[r].call(this,t);t.target=null}}},pn=["00","01","02","03","04","05","06","07","08","09","0a","0b","0c","0d","0e","0f","10","11","12","13","14","15","16","17","18","19","1a","1b","1c","1d","1e","1f","20","21","22","23","24","25","26","27","28","29","2a","2b","2c","2d","2e","2f","30","31","32","33","34","35","36","37","38","39","3a","3b","3c","3d","3e","3f","40","41","42","43","44","45","46","47","48","49","4a","4b","4c","4d","4e","4f","50","51","52","53","54","55","56","57","58","59","5a","5b","5c","5d","5e","5f","60","61","62","63","64","65","66","67","68","69","6a","6b","6c","6d","6e","6f","70","71","72","73","74","75","76","77","78","79","7a","7b","7c","7d","7e","7f","80","81","82","83","84","85","86","87","88","89","8a","8b","8c","8d","8e","8f","90","91","92","93","94","95","96","97","98","99","9a","9b","9c","9d","9e","9f","a0","a1","a2","a3","a4","a5","a6","a7","a8","a9","aa","ab","ac","ad","ae","af","b0","b1","b2","b3","b4","b5","b6","b7","b8","b9","ba","bb","bc","bd","be","bf","c0","c1","c2","c3","c4","c5","c6","c7","c8","c9","ca","cb","cc","cd","ce","cf","d0","d1","d2","d3","d4","d5","d6","d7","d8","d9","da","db","dc","dd","de","df","e0","e1","e2","e3","e4","e5","e6","e7","e8","e9","ea","eb","ec","ed","ee","ef","f0","f1","f2","f3","f4","f5","f6","f7","f8","f9","fa","fb","fc","fd","fe","ff"],$f=1234567,Qs=Math.PI/180,Zr=180/Math.PI;function zn(){let s=Math.random()*4294967295|0,t=Math.random()*4294967295|0,e=Math.random()*4294967295|0,n=Math.random()*4294967295|0;return(pn[s&255]+pn[s>>8&255]+pn[s>>16&255]+pn[s>>24&255]+"-"+pn[t&255]+pn[t>>8&255]+"-"+pn[t>>16&15|64]+pn[t>>24&255]+"-"+pn[e&63|128]+pn[e>>8&255]+"-"+pn[e>>16&255]+pn[e>>24&255]+pn[n&255]+pn[n>>8&255]+pn[n>>16&255]+pn[n>>24&255]).toLowerCase()}function He(s,t,e){return Math.max(t,Math.min(e,s))}function Sf(s,t){return(s%t+t)%t}function wx(s,t,e,n,i){return n+(s-t)*(i-n)/(e-t)}function Ax(s,t,e){return s!==t?(e-s)/(t-s):0}function Ko(s,t,e){return(1-e)*s+e*t}function Rx(s,t,e,n){return Ko(s,t,1-Math.exp(-e*n))}function Cx(s,t=1){return t-Math.abs(Sf(s,t*2)-t)}function Px(s,t,e){return s<=t?0:s>=e?1:(s=(s-t)/(e-t),s*s*(3-2*s))}function Ix(s,t,e){return s<=t?0:s>=e?1:(s=(s-t)/(e-t),s*s*s*(s*(s*6-15)+10))}function Dx(s,t){return s+Math.floor(Math.random()*(t-s+1))}function Lx(s,t){return s+Math.random()*(t-s)}function Ux(s){return s*(.5-Math.random())}function Nx(s){s!==void 0&&($f=s);let t=$f+=1831565813;return t=Math.imul(t^t>>>15,t|1),t^=t+Math.imul(t^t>>>7,t|61),((t^t>>>14)>>>0)/4294967296}function Ox(s){return s*Qs}function Fx(s){return s*Zr}function Bx(s){return(s&s-1)===0&&s!==0}function zx(s){return Math.pow(2,Math.ceil(Math.log(s)/Math.LN2))}function kx(s){return Math.pow(2,Math.floor(Math.log(s)/Math.LN2))}function Hx(s,t,e,n,i){let r=Math.cos,o=Math.sin,a=r(e/2),l=o(e/2),c=r((t+n)/2),h=o((t+n)/2),u=r((t-n)/2),d=o((t-n)/2),f=r((n-t)/2),m=o((n-t)/2);switch(i){case"XYX":s.set(a*h,l*u,l*d,a*c);break;case"YZY":s.set(l*d,a*h,l*u,a*c);break;case"ZXZ":s.set(l*u,l*d,a*h,a*c);break;case"XZX":s.set(a*h,l*m,l*f,a*c);break;case"YXY":s.set(l*f,a*h,l*m,a*c);break;case"ZYZ":s.set(l*m,l*f,a*h,a*c);break;default:console.warn("THREE.MathUtils: .setQuaternionFromProperEuler() encountered an unknown order: "+i)}}function bn(s,t){switch(t.constructor){case Float32Array:return s;case Uint32Array:return s/4294967295;case Uint16Array:return s/65535;case Uint8Array:return s/255;case Int32Array:return Math.max(s/2147483647,-1);case Int16Array:return Math.max(s/32767,-1);case Int8Array:return Math.max(s/127,-1);default:throw new Error("Invalid component type.")}}function re(s,t){switch(t.constructor){case Float32Array:return s;case Uint32Array:return Math.round(s*4294967295);case Uint16Array:return Math.round(s*65535);case Uint8Array:return Math.round(s*255);case Int32Array:return Math.round(s*2147483647);case Int16Array:return Math.round(s*32767);case Int8Array:return Math.round(s*127);default:throw new Error("Invalid component type.")}}var Ef={DEG2RAD:Qs,RAD2DEG:Zr,generateUUID:zn,clamp:He,euclideanModulo:Sf,mapLinear:wx,inverseLerp:Ax,lerp:Ko,damp:Rx,pingpong:Cx,smoothstep:Px,smootherstep:Ix,randInt:Dx,randFloat:Lx,randFloatSpread:Ux,seededRandom:Nx,degToRad:Ox,radToDeg:Fx,isPowerOfTwo:Bx,ceilPowerOfTwo:zx,floorPowerOfTwo:kx,setQuaternionFromProperEuler:Hx,normalize:re,denormalize:bn},nt=class s{constructor(t=0,e=0){s.prototype.isVector2=!0,this.x=t,this.y=e}get width(){return this.x}set width(t){this.x=t}get height(){return this.y}set height(t){this.y=t}set(t,e){return this.x=t,this.y=e,this}setScalar(t){return this.x=t,this.y=t,this}setX(t){return this.x=t,this}setY(t){return this.y=t,this}setComponent(t,e){switch(t){case 0:this.x=e;break;case 1:this.y=e;break;default:throw new Error("index is out of range: "+t)}return this}getComponent(t){switch(t){case 0:return this.x;case 1:return this.y;default:throw new Error("index is out of range: "+t)}}clone(){return new this.constructor(this.x,this.y)}copy(t){return this.x=t.x,this.y=t.y,this}add(t){return this.x+=t.x,this.y+=t.y,this}addScalar(t){return this.x+=t,this.y+=t,this}addVectors(t,e){return this.x=t.x+e.x,this.y=t.y+e.y,this}addScaledVector(t,e){return this.x+=t.x*e,this.y+=t.y*e,this}sub(t){return this.x-=t.x,this.y-=t.y,this}subScalar(t){return this.x-=t,this.y-=t,this}subVectors(t,e){return this.x=t.x-e.x,this.y=t.y-e.y,this}multiply(t){return this.x*=t.x,this.y*=t.y,this}multiplyScalar(t){return this.x*=t,this.y*=t,this}divide(t){return this.x/=t.x,this.y/=t.y,this}divideScalar(t){return this.multiplyScalar(1/t)}applyMatrix3(t){let e=this.x,n=this.y,i=t.elements;return this.x=i[0]*e+i[3]*n+i[6],this.y=i[1]*e+i[4]*n+i[7],this}min(t){return this.x=Math.min(this.x,t.x),this.y=Math.min(this.y,t.y),this}max(t){return this.x=Math.max(this.x,t.x),this.y=Math.max(this.y,t.y),this}clamp(t,e){return this.x=Math.max(t.x,Math.min(e.x,this.x)),this.y=Math.max(t.y,Math.min(e.y,this.y)),this}clampScalar(t,e){return this.x=Math.max(t,Math.min(e,this.x)),this.y=Math.max(t,Math.min(e,this.y)),this}clampLength(t,e){let n=this.length();return this.divideScalar(n||1).multiplyScalar(Math.max(t,Math.min(e,n)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this}negate(){return this.x=-this.x,this.y=-this.y,this}dot(t){return this.x*t.x+this.y*t.y}cross(t){return this.x*t.y-this.y*t.x}lengthSq(){return this.x*this.x+this.y*this.y}length(){return Math.sqrt(this.x*this.x+this.y*this.y)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)}normalize(){return this.divideScalar(this.length()||1)}angle(){return Math.atan2(-this.y,-this.x)+Math.PI}angleTo(t){let e=Math.sqrt(this.lengthSq()*t.lengthSq());if(e===0)return Math.PI/2;let n=this.dot(t)/e;return Math.acos(He(n,-1,1))}distanceTo(t){return Math.sqrt(this.distanceToSquared(t))}distanceToSquared(t){let e=this.x-t.x,n=this.y-t.y;return e*e+n*n}manhattanDistanceTo(t){return Math.abs(this.x-t.x)+Math.abs(this.y-t.y)}setLength(t){return this.normalize().multiplyScalar(t)}lerp(t,e){return this.x+=(t.x-this.x)*e,this.y+=(t.y-this.y)*e,this}lerpVectors(t,e,n){return this.x=t.x+(e.x-t.x)*n,this.y=t.y+(e.y-t.y)*n,this}equals(t){return t.x===this.x&&t.y===this.y}fromArray(t,e=0){return this.x=t[e],this.y=t[e+1],this}toArray(t=[],e=0){return t[e]=this.x,t[e+1]=this.y,t}fromBufferAttribute(t,e){return this.x=t.getX(e),this.y=t.getY(e),this}rotateAround(t,e){let n=Math.cos(e),i=Math.sin(e),r=this.x-t.x,o=this.y-t.y;return this.x=r*n-o*i+t.x,this.y=r*i+o*n+t.y,this}random(){return this.x=Math.random(),this.y=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y}},se=class s{constructor(t,e,n,i,r,o,a,l,c){s.prototype.isMatrix3=!0,this.elements=[1,0,0,0,1,0,0,0,1],t!==void 0&&this.set(t,e,n,i,r,o,a,l,c)}set(t,e,n,i,r,o,a,l,c){let h=this.elements;return h[0]=t,h[1]=i,h[2]=a,h[3]=e,h[4]=r,h[5]=l,h[6]=n,h[7]=o,h[8]=c,this}identity(){return this.set(1,0,0,0,1,0,0,0,1),this}copy(t){let e=this.elements,n=t.elements;return e[0]=n[0],e[1]=n[1],e[2]=n[2],e[3]=n[3],e[4]=n[4],e[5]=n[5],e[6]=n[6],e[7]=n[7],e[8]=n[8],this}extractBasis(t,e,n){return t.setFromMatrix3Column(this,0),e.setFromMatrix3Column(this,1),n.setFromMatrix3Column(this,2),this}setFromMatrix4(t){let e=t.elements;return this.set(e[0],e[4],e[8],e[1],e[5],e[9],e[2],e[6],e[10]),this}multiply(t){return this.multiplyMatrices(this,t)}premultiply(t){return this.multiplyMatrices(t,this)}multiplyMatrices(t,e){let n=t.elements,i=e.elements,r=this.elements,o=n[0],a=n[3],l=n[6],c=n[1],h=n[4],u=n[7],d=n[2],f=n[5],m=n[8],x=i[0],g=i[3],p=i[6],y=i[1],_=i[4],v=i[7],R=i[2],E=i[5],A=i[8];return r[0]=o*x+a*y+l*R,r[3]=o*g+a*_+l*E,r[6]=o*p+a*v+l*A,r[1]=c*x+h*y+u*R,r[4]=c*g+h*_+u*E,r[7]=c*p+h*v+u*A,r[2]=d*x+f*y+m*R,r[5]=d*g+f*_+m*E,r[8]=d*p+f*v+m*A,this}multiplyScalar(t){let e=this.elements;return e[0]*=t,e[3]*=t,e[6]*=t,e[1]*=t,e[4]*=t,e[7]*=t,e[2]*=t,e[5]*=t,e[8]*=t,this}determinant(){let t=this.elements,e=t[0],n=t[1],i=t[2],r=t[3],o=t[4],a=t[5],l=t[6],c=t[7],h=t[8];return e*o*h-e*a*c-n*r*h+n*a*l+i*r*c-i*o*l}invert(){let t=this.elements,e=t[0],n=t[1],i=t[2],r=t[3],o=t[4],a=t[5],l=t[6],c=t[7],h=t[8],u=h*o-a*c,d=a*l-h*r,f=c*r-o*l,m=e*u+n*d+i*f;if(m===0)return this.set(0,0,0,0,0,0,0,0,0);let x=1/m;return t[0]=u*x,t[1]=(i*c-h*n)*x,t[2]=(a*n-i*o)*x,t[3]=d*x,t[4]=(h*e-i*l)*x,t[5]=(i*r-a*e)*x,t[6]=f*x,t[7]=(n*l-c*e)*x,t[8]=(o*e-n*r)*x,this}transpose(){let t,e=this.elements;return t=e[1],e[1]=e[3],e[3]=t,t=e[2],e[2]=e[6],e[6]=t,t=e[5],e[5]=e[7],e[7]=t,this}getNormalMatrix(t){return this.setFromMatrix4(t).invert().transpose()}transposeIntoArray(t){let e=this.elements;return t[0]=e[0],t[1]=e[3],t[2]=e[6],t[3]=e[1],t[4]=e[4],t[5]=e[7],t[6]=e[2],t[7]=e[5],t[8]=e[8],this}setUvTransform(t,e,n,i,r,o,a){let l=Math.cos(r),c=Math.sin(r);return this.set(n*l,n*c,-n*(l*o+c*a)+o+t,-i*c,i*l,-i*(-c*o+l*a)+a+e,0,0,1),this}scale(t,e){return this.premultiply(tu.makeScale(t,e)),this}rotate(t){return this.premultiply(tu.makeRotation(-t)),this}translate(t,e){return this.premultiply(tu.makeTranslation(t,e)),this}makeTranslation(t,e){return t.isVector2?this.set(1,0,t.x,0,1,t.y,0,0,1):this.set(1,0,t,0,1,e,0,0,1),this}makeRotation(t){let e=Math.cos(t),n=Math.sin(t);return this.set(e,-n,0,n,e,0,0,0,1),this}makeScale(t,e){return this.set(t,0,0,0,e,0,0,0,1),this}equals(t){let e=this.elements,n=t.elements;for(let i=0;i<9;i++)if(e[i]!==n[i])return!1;return!0}fromArray(t,e=0){for(let n=0;n<9;n++)this.elements[n]=t[n+e];return this}toArray(t=[],e=0){let n=this.elements;return t[e]=n[0],t[e+1]=n[1],t[e+2]=n[2],t[e+3]=n[3],t[e+4]=n[4],t[e+5]=n[5],t[e+6]=n[6],t[e+7]=n[7],t[e+8]=n[8],t}clone(){return new this.constructor().fromArray(this.elements)}},tu=new se;function pm(s){for(let t=s.length-1;t>=0;--t)if(s[t]>=65535)return!0;return!1}var Vx={Int8Array,Uint8Array,Uint8ClampedArray,Int16Array,Uint16Array,Int32Array,Uint32Array,Float32Array,Float64Array};function Hr(s,t){return new Vx[s](t)}function la(s){return document.createElementNS("http://www.w3.org/1999/xhtml",s)}function mm(){let s=la("canvas");return s.style.display="block",s}var tp={};function Ho(s){s in tp||(tp[s]=!0,console.warn(s))}function Gx(s,t,e){return new Promise(function(n,i){function r(){switch(s.clientWaitSync(t,s.SYNC_FLUSH_COMMANDS_BIT,0)){case s.WAIT_FAILED:i();break;case s.TIMEOUT_EXPIRED:setTimeout(r,e);break;default:n()}}setTimeout(r,e)})}function Wx(s){let t=s.elements;t[2]=.5*t[2]+.5*t[3],t[6]=.5*t[6]+.5*t[7],t[10]=.5*t[10]+.5*t[11],t[14]=.5*t[14]+.5*t[15]}function Xx(s){let t=s.elements;t[11]===-1?(t[10]=-t[10]-1,t[14]=-t[14]):(t[10]=-t[10],t[14]=-t[14]+1)}var fe={enabled:!0,workingColorSpace:Qi,spaces:{},convert:function(s,t,e){return this.enabled===!1||t===e||!t||!e||(this.spaces[t].transfer===_e&&(s.r=Hi(s.r),s.g=Hi(s.g),s.b=Hi(s.b)),this.spaces[t].primaries!==this.spaces[e].primaries&&(s.applyMatrix3(this.spaces[t].toXYZ),s.applyMatrix3(this.spaces[e].fromXYZ)),this.spaces[e].transfer===_e&&(s.r=Wr(s.r),s.g=Wr(s.g),s.b=Wr(s.b))),s},fromWorkingColorSpace:function(s,t){return this.convert(s,this.workingColorSpace,t)},toWorkingColorSpace:function(s,t){return this.convert(s,t,this.workingColorSpace)},getPrimaries:function(s){return this.spaces[s].primaries},getTransfer:function(s){return s===Oi?za:this.spaces[s].transfer},getLuminanceCoefficients:function(s,t=this.workingColorSpace){return s.fromArray(this.spaces[t].luminanceCoefficients)},define:function(s){Object.assign(this.spaces,s)},_getMatrix:function(s,t,e){return s.copy(this.spaces[t].toXYZ).multiply(this.spaces[e].fromXYZ)},_getDrawingBufferColorSpace:function(s){return this.spaces[s].outputColorSpaceConfig.drawingBufferColorSpace},_getUnpackColorSpace:function(s=this.workingColorSpace){return this.spaces[s].workingColorSpaceConfig.unpackColorSpace}};function Hi(s){return s<.04045?s*.0773993808:Math.pow(s*.9478672986+.0521327014,2.4)}function Wr(s){return s<.0031308?s*12.92:1.055*Math.pow(s,.41666)-.055}var ep=[.64,.33,.3,.6,.15,.06],np=[.2126,.7152,.0722],ip=[.3127,.329],sp=new se().set(.4123908,.3575843,.1804808,.212639,.7151687,.0721923,.0193308,.1191948,.9505322),rp=new se().set(3.2409699,-1.5373832,-.4986108,-.9692436,1.8759675,.0415551,.0556301,-.203977,1.0569715);fe.define({[Qi]:{primaries:ep,whitePoint:ip,transfer:za,toXYZ:sp,fromXYZ:rp,luminanceCoefficients:np,workingColorSpaceConfig:{unpackColorSpace:ke},outputColorSpaceConfig:{drawingBufferColorSpace:ke}},[ke]:{primaries:ep,whitePoint:ip,transfer:_e,toXYZ:sp,fromXYZ:rp,luminanceCoefficients:np,outputColorSpaceConfig:{drawingBufferColorSpace:ke}}});var br,Ec=class{static getDataURL(t){if(/^data:/i.test(t.src)||typeof HTMLCanvasElement>"u")return t.src;let e;if(t instanceof HTMLCanvasElement)e=t;else{br===void 0&&(br=la("canvas")),br.width=t.width,br.height=t.height;let n=br.getContext("2d");t instanceof ImageData?n.putImageData(t,0,0):n.drawImage(t,0,0,t.width,t.height),e=br}return e.width>2048||e.height>2048?(console.warn("THREE.ImageUtils.getDataURL: Image converted to jpg for performance reasons",t),e.toDataURL("image/jpeg",.6)):e.toDataURL("image/png")}static sRGBToLinear(t){if(typeof HTMLImageElement<"u"&&t instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&t instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&t instanceof ImageBitmap){let e=la("canvas");e.width=t.width,e.height=t.height;let n=e.getContext("2d");n.drawImage(t,0,0,t.width,t.height);let i=n.getImageData(0,0,t.width,t.height),r=i.data;for(let o=0;o<r.length;o++)r[o]=Hi(r[o]/255)*255;return n.putImageData(i,0,0),e}else if(t.data){let e=t.data.slice(0);for(let n=0;n<e.length;n++)e instanceof Uint8Array||e instanceof Uint8ClampedArray?e[n]=Math.floor(Hi(e[n]/255)*255):e[n]=Hi(e[n]);return{data:e,width:t.width,height:t.height}}else return console.warn("THREE.ImageUtils.sRGBToLinear(): Unsupported image type. No color space conversion applied."),t}},Yx=0,Bi=class{constructor(t=null){this.isSource=!0,Object.defineProperty(this,"id",{value:Yx++}),this.uuid=zn(),this.data=t,this.dataReady=!0,this.version=0}set needsUpdate(t){t===!0&&this.version++}toJSON(t){let e=t===void 0||typeof t=="string";if(!e&&t.images[this.uuid]!==void 0)return t.images[this.uuid];let n={uuid:this.uuid,url:""},i=this.data;if(i!==null){let r;if(Array.isArray(i)){r=[];for(let o=0,a=i.length;o<a;o++)i[o].isDataTexture?r.push(eu(i[o].image)):r.push(eu(i[o]))}else r=eu(i);n.url=r}return e||(t.images[this.uuid]=n),n}};function eu(s){return typeof HTMLImageElement<"u"&&s instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&s instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&s instanceof ImageBitmap?Ec.getDataURL(s):s.data?{data:Array.from(s.data),width:s.width,height:s.height,type:s.data.constructor.name}:(console.warn("THREE.Texture: Unable to serialize Texture."),{})}var qx=0,$e=class s extends Jn{constructor(t=s.DEFAULT_IMAGE,e=s.DEFAULT_MAPPING,n=qn,i=qn,r=Ve,o=fi,a=cn,l=Zn,c=s.DEFAULT_ANISOTROPY,h=Oi){super(),this.isTexture=!0,Object.defineProperty(this,"id",{value:qx++}),this.uuid=zn(),this.name="",this.source=new Bi(t),this.mipmaps=[],this.mapping=e,this.channel=0,this.wrapS=n,this.wrapT=i,this.magFilter=r,this.minFilter=o,this.anisotropy=c,this.format=a,this.internalFormat=null,this.type=l,this.offset=new nt(0,0),this.repeat=new nt(1,1),this.center=new nt(0,0),this.rotation=0,this.matrixAutoUpdate=!0,this.matrix=new se,this.generateMipmaps=!0,this.premultiplyAlpha=!1,this.flipY=!0,this.unpackAlignment=4,this.colorSpace=h,this.userData={},this.version=0,this.onUpdate=null,this.isRenderTargetTexture=!1,this.pmremVersion=0}get image(){return this.source.data}set image(t=null){this.source.data=t}updateMatrix(){this.matrix.setUvTransform(this.offset.x,this.offset.y,this.repeat.x,this.repeat.y,this.rotation,this.center.x,this.center.y)}clone(){return new this.constructor().copy(this)}copy(t){return this.name=t.name,this.source=t.source,this.mipmaps=t.mipmaps.slice(0),this.mapping=t.mapping,this.channel=t.channel,this.wrapS=t.wrapS,this.wrapT=t.wrapT,this.magFilter=t.magFilter,this.minFilter=t.minFilter,this.anisotropy=t.anisotropy,this.format=t.format,this.internalFormat=t.internalFormat,this.type=t.type,this.offset.copy(t.offset),this.repeat.copy(t.repeat),this.center.copy(t.center),this.rotation=t.rotation,this.matrixAutoUpdate=t.matrixAutoUpdate,this.matrix.copy(t.matrix),this.generateMipmaps=t.generateMipmaps,this.premultiplyAlpha=t.premultiplyAlpha,this.flipY=t.flipY,this.unpackAlignment=t.unpackAlignment,this.colorSpace=t.colorSpace,this.userData=JSON.parse(JSON.stringify(t.userData)),this.needsUpdate=!0,this}toJSON(t){let e=t===void 0||typeof t=="string";if(!e&&t.textures[this.uuid]!==void 0)return t.textures[this.uuid];let n={metadata:{version:4.6,type:"Texture",generator:"Texture.toJSON"},uuid:this.uuid,name:this.name,image:this.source.toJSON(t).uuid,mapping:this.mapping,channel:this.channel,repeat:[this.repeat.x,this.repeat.y],offset:[this.offset.x,this.offset.y],center:[this.center.x,this.center.y],rotation:this.rotation,wrap:[this.wrapS,this.wrapT],format:this.format,internalFormat:this.internalFormat,type:this.type,colorSpace:this.colorSpace,minFilter:this.minFilter,magFilter:this.magFilter,anisotropy:this.anisotropy,flipY:this.flipY,generateMipmaps:this.generateMipmaps,premultiplyAlpha:this.premultiplyAlpha,unpackAlignment:this.unpackAlignment};return Object.keys(this.userData).length>0&&(n.userData=this.userData),e||(t.textures[this.uuid]=n),n}dispose(){this.dispatchEvent({type:"dispose"})}transformUv(t){if(this.mapping!==Eh)return t;if(t.applyMatrix3(this.matrix),t.x<0||t.x>1)switch(this.wrapS){case Sn:t.x=t.x-Math.floor(t.x);break;case qn:t.x=t.x<0?0:1;break;case ia:Math.abs(Math.floor(t.x)%2)===1?t.x=Math.ceil(t.x)-t.x:t.x=t.x-Math.floor(t.x);break}if(t.y<0||t.y>1)switch(this.wrapT){case Sn:t.y=t.y-Math.floor(t.y);break;case qn:t.y=t.y<0?0:1;break;case ia:Math.abs(Math.floor(t.y)%2)===1?t.y=Math.ceil(t.y)-t.y:t.y=t.y-Math.floor(t.y);break}return this.flipY&&(t.y=1-t.y),t}set needsUpdate(t){t===!0&&(this.version++,this.source.needsUpdate=!0)}set needsPMREMUpdate(t){t===!0&&this.pmremVersion++}};$e.DEFAULT_IMAGE=null;$e.DEFAULT_MAPPING=Eh;$e.DEFAULT_ANISOTROPY=1;var me=class s{constructor(t=0,e=0,n=0,i=1){s.prototype.isVector4=!0,this.x=t,this.y=e,this.z=n,this.w=i}get width(){return this.z}set width(t){this.z=t}get height(){return this.w}set height(t){this.w=t}set(t,e,n,i){return this.x=t,this.y=e,this.z=n,this.w=i,this}setScalar(t){return this.x=t,this.y=t,this.z=t,this.w=t,this}setX(t){return this.x=t,this}setY(t){return this.y=t,this}setZ(t){return this.z=t,this}setW(t){return this.w=t,this}setComponent(t,e){switch(t){case 0:this.x=e;break;case 1:this.y=e;break;case 2:this.z=e;break;case 3:this.w=e;break;default:throw new Error("index is out of range: "+t)}return this}getComponent(t){switch(t){case 0:return this.x;case 1:return this.y;case 2:return this.z;case 3:return this.w;default:throw new Error("index is out of range: "+t)}}clone(){return new this.constructor(this.x,this.y,this.z,this.w)}copy(t){return this.x=t.x,this.y=t.y,this.z=t.z,this.w=t.w!==void 0?t.w:1,this}add(t){return this.x+=t.x,this.y+=t.y,this.z+=t.z,this.w+=t.w,this}addScalar(t){return this.x+=t,this.y+=t,this.z+=t,this.w+=t,this}addVectors(t,e){return this.x=t.x+e.x,this.y=t.y+e.y,this.z=t.z+e.z,this.w=t.w+e.w,this}addScaledVector(t,e){return this.x+=t.x*e,this.y+=t.y*e,this.z+=t.z*e,this.w+=t.w*e,this}sub(t){return this.x-=t.x,this.y-=t.y,this.z-=t.z,this.w-=t.w,this}subScalar(t){return this.x-=t,this.y-=t,this.z-=t,this.w-=t,this}subVectors(t,e){return this.x=t.x-e.x,this.y=t.y-e.y,this.z=t.z-e.z,this.w=t.w-e.w,this}multiply(t){return this.x*=t.x,this.y*=t.y,this.z*=t.z,this.w*=t.w,this}multiplyScalar(t){return this.x*=t,this.y*=t,this.z*=t,this.w*=t,this}applyMatrix4(t){let e=this.x,n=this.y,i=this.z,r=this.w,o=t.elements;return this.x=o[0]*e+o[4]*n+o[8]*i+o[12]*r,this.y=o[1]*e+o[5]*n+o[9]*i+o[13]*r,this.z=o[2]*e+o[6]*n+o[10]*i+o[14]*r,this.w=o[3]*e+o[7]*n+o[11]*i+o[15]*r,this}divide(t){return this.x/=t.x,this.y/=t.y,this.z/=t.z,this.w/=t.w,this}divideScalar(t){return this.multiplyScalar(1/t)}setAxisAngleFromQuaternion(t){this.w=2*Math.acos(t.w);let e=Math.sqrt(1-t.w*t.w);return e<1e-4?(this.x=1,this.y=0,this.z=0):(this.x=t.x/e,this.y=t.y/e,this.z=t.z/e),this}setAxisAngleFromRotationMatrix(t){let e,n,i,r,l=t.elements,c=l[0],h=l[4],u=l[8],d=l[1],f=l[5],m=l[9],x=l[2],g=l[6],p=l[10];if(Math.abs(h-d)<.01&&Math.abs(u-x)<.01&&Math.abs(m-g)<.01){if(Math.abs(h+d)<.1&&Math.abs(u+x)<.1&&Math.abs(m+g)<.1&&Math.abs(c+f+p-3)<.1)return this.set(1,0,0,0),this;e=Math.PI;let _=(c+1)/2,v=(f+1)/2,R=(p+1)/2,E=(h+d)/4,A=(u+x)/4,C=(m+g)/4;return _>v&&_>R?_<.01?(n=0,i=.707106781,r=.707106781):(n=Math.sqrt(_),i=E/n,r=A/n):v>R?v<.01?(n=.707106781,i=0,r=.707106781):(i=Math.sqrt(v),n=E/i,r=C/i):R<.01?(n=.707106781,i=.707106781,r=0):(r=Math.sqrt(R),n=A/r,i=C/r),this.set(n,i,r,e),this}let y=Math.sqrt((g-m)*(g-m)+(u-x)*(u-x)+(d-h)*(d-h));return Math.abs(y)<.001&&(y=1),this.x=(g-m)/y,this.y=(u-x)/y,this.z=(d-h)/y,this.w=Math.acos((c+f+p-1)/2),this}setFromMatrixPosition(t){let e=t.elements;return this.x=e[12],this.y=e[13],this.z=e[14],this.w=e[15],this}min(t){return this.x=Math.min(this.x,t.x),this.y=Math.min(this.y,t.y),this.z=Math.min(this.z,t.z),this.w=Math.min(this.w,t.w),this}max(t){return this.x=Math.max(this.x,t.x),this.y=Math.max(this.y,t.y),this.z=Math.max(this.z,t.z),this.w=Math.max(this.w,t.w),this}clamp(t,e){return this.x=Math.max(t.x,Math.min(e.x,this.x)),this.y=Math.max(t.y,Math.min(e.y,this.y)),this.z=Math.max(t.z,Math.min(e.z,this.z)),this.w=Math.max(t.w,Math.min(e.w,this.w)),this}clampScalar(t,e){return this.x=Math.max(t,Math.min(e,this.x)),this.y=Math.max(t,Math.min(e,this.y)),this.z=Math.max(t,Math.min(e,this.z)),this.w=Math.max(t,Math.min(e,this.w)),this}clampLength(t,e){let n=this.length();return this.divideScalar(n||1).multiplyScalar(Math.max(t,Math.min(e,n)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this.w=Math.floor(this.w),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this.w=Math.ceil(this.w),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this.w=Math.round(this.w),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this.w=Math.trunc(this.w),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this.w=-this.w,this}dot(t){return this.x*t.x+this.y*t.y+this.z*t.z+this.w*t.w}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)+Math.abs(this.w)}normalize(){return this.divideScalar(this.length()||1)}setLength(t){return this.normalize().multiplyScalar(t)}lerp(t,e){return this.x+=(t.x-this.x)*e,this.y+=(t.y-this.y)*e,this.z+=(t.z-this.z)*e,this.w+=(t.w-this.w)*e,this}lerpVectors(t,e,n){return this.x=t.x+(e.x-t.x)*n,this.y=t.y+(e.y-t.y)*n,this.z=t.z+(e.z-t.z)*n,this.w=t.w+(e.w-t.w)*n,this}equals(t){return t.x===this.x&&t.y===this.y&&t.z===this.z&&t.w===this.w}fromArray(t,e=0){return this.x=t[e],this.y=t[e+1],this.z=t[e+2],this.w=t[e+3],this}toArray(t=[],e=0){return t[e]=this.x,t[e+1]=this.y,t[e+2]=this.z,t[e+3]=this.w,t}fromBufferAttribute(t,e){return this.x=t.getX(e),this.y=t.getY(e),this.z=t.getZ(e),this.w=t.getW(e),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this.w=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z,yield this.w}},Tc=class extends Jn{constructor(t=1,e=1,n={}){super(),this.isRenderTarget=!0,this.width=t,this.height=e,this.depth=1,this.scissor=new me(0,0,t,e),this.scissorTest=!1,this.viewport=new me(0,0,t,e);let i={width:t,height:e,depth:1};n=Object.assign({generateMipmaps:!1,internalFormat:null,minFilter:Ve,depthBuffer:!0,stencilBuffer:!1,resolveDepthBuffer:!0,resolveStencilBuffer:!0,depthTexture:null,samples:0,count:1},n);let r=new $e(i,n.mapping,n.wrapS,n.wrapT,n.magFilter,n.minFilter,n.format,n.type,n.anisotropy,n.colorSpace);r.flipY=!1,r.generateMipmaps=n.generateMipmaps,r.internalFormat=n.internalFormat,this.textures=[];let o=n.count;for(let a=0;a<o;a++)this.textures[a]=r.clone(),this.textures[a].isRenderTargetTexture=!0;this.depthBuffer=n.depthBuffer,this.stencilBuffer=n.stencilBuffer,this.resolveDepthBuffer=n.resolveDepthBuffer,this.resolveStencilBuffer=n.resolveStencilBuffer,this.depthTexture=n.depthTexture,this.samples=n.samples}get texture(){return this.textures[0]}set texture(t){this.textures[0]=t}setSize(t,e,n=1){if(this.width!==t||this.height!==e||this.depth!==n){this.width=t,this.height=e,this.depth=n;for(let i=0,r=this.textures.length;i<r;i++)this.textures[i].image.width=t,this.textures[i].image.height=e,this.textures[i].image.depth=n;this.dispose()}this.viewport.set(0,0,t,e),this.scissor.set(0,0,t,e)}clone(){return new this.constructor().copy(this)}copy(t){this.width=t.width,this.height=t.height,this.depth=t.depth,this.scissor.copy(t.scissor),this.scissorTest=t.scissorTest,this.viewport.copy(t.viewport),this.textures.length=0;for(let n=0,i=t.textures.length;n<i;n++)this.textures[n]=t.textures[n].clone(),this.textures[n].isRenderTargetTexture=!0;let e=Object.assign({},t.texture.image);return this.texture.source=new Bi(e),this.depthBuffer=t.depthBuffer,this.stencilBuffer=t.stencilBuffer,this.resolveDepthBuffer=t.resolveDepthBuffer,this.resolveStencilBuffer=t.resolveStencilBuffer,t.depthTexture!==null&&(this.depthTexture=t.depthTexture.clone()),this.samples=t.samples,this}dispose(){this.dispatchEvent({type:"dispose"})}},Ue=class extends Tc{constructor(t=1,e=1,n={}){super(t,e,n),this.isWebGLRenderTarget=!0}},Jr=class extends $e{constructor(t=null,e=1,n=1,i=1){super(null),this.isDataArrayTexture=!0,this.image={data:t,width:e,height:n,depth:i},this.magFilter=je,this.minFilter=je,this.wrapR=qn,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1,this.layerUpdates=new Set}addLayerUpdate(t){this.layerUpdates.add(t)}clearLayerUpdates(){this.layerUpdates.clear()}},qu=class extends Ue{constructor(t=1,e=1,n=1,i={}){super(t,e,i),this.isWebGLArrayRenderTarget=!0,this.depth=n,this.texture=new Jr(null,t,e,n),this.texture.isRenderTargetTexture=!0}},ca=class extends $e{constructor(t=null,e=1,n=1,i=1){super(null),this.isData3DTexture=!0,this.image={data:t,width:e,height:n,depth:i},this.magFilter=je,this.minFilter=je,this.wrapR=qn,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1}},Zu=class extends Ue{constructor(t=1,e=1,n=1,i={}){super(t,e,i),this.isWebGL3DRenderTarget=!0,this.depth=n,this.texture=new ca(null,t,e,n),this.texture.isRenderTargetTexture=!0}},en=class{constructor(t=0,e=0,n=0,i=1){this.isQuaternion=!0,this._x=t,this._y=e,this._z=n,this._w=i}static slerpFlat(t,e,n,i,r,o,a){let l=n[i+0],c=n[i+1],h=n[i+2],u=n[i+3],d=r[o+0],f=r[o+1],m=r[o+2],x=r[o+3];if(a===0){t[e+0]=l,t[e+1]=c,t[e+2]=h,t[e+3]=u;return}if(a===1){t[e+0]=d,t[e+1]=f,t[e+2]=m,t[e+3]=x;return}if(u!==x||l!==d||c!==f||h!==m){let g=1-a,p=l*d+c*f+h*m+u*x,y=p>=0?1:-1,_=1-p*p;if(_>Number.EPSILON){let R=Math.sqrt(_),E=Math.atan2(R,p*y);g=Math.sin(g*E)/R,a=Math.sin(a*E)/R}let v=a*y;if(l=l*g+d*v,c=c*g+f*v,h=h*g+m*v,u=u*g+x*v,g===1-a){let R=1/Math.sqrt(l*l+c*c+h*h+u*u);l*=R,c*=R,h*=R,u*=R}}t[e]=l,t[e+1]=c,t[e+2]=h,t[e+3]=u}static multiplyQuaternionsFlat(t,e,n,i,r,o){let a=n[i],l=n[i+1],c=n[i+2],h=n[i+3],u=r[o],d=r[o+1],f=r[o+2],m=r[o+3];return t[e]=a*m+h*u+l*f-c*d,t[e+1]=l*m+h*d+c*u-a*f,t[e+2]=c*m+h*f+a*d-l*u,t[e+3]=h*m-a*u-l*d-c*f,t}get x(){return this._x}set x(t){this._x=t,this._onChangeCallback()}get y(){return this._y}set y(t){this._y=t,this._onChangeCallback()}get z(){return this._z}set z(t){this._z=t,this._onChangeCallback()}get w(){return this._w}set w(t){this._w=t,this._onChangeCallback()}set(t,e,n,i){return this._x=t,this._y=e,this._z=n,this._w=i,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._w)}copy(t){return this._x=t.x,this._y=t.y,this._z=t.z,this._w=t.w,this._onChangeCallback(),this}setFromEuler(t,e=!0){let n=t._x,i=t._y,r=t._z,o=t._order,a=Math.cos,l=Math.sin,c=a(n/2),h=a(i/2),u=a(r/2),d=l(n/2),f=l(i/2),m=l(r/2);switch(o){case"XYZ":this._x=d*h*u+c*f*m,this._y=c*f*u-d*h*m,this._z=c*h*m+d*f*u,this._w=c*h*u-d*f*m;break;case"YXZ":this._x=d*h*u+c*f*m,this._y=c*f*u-d*h*m,this._z=c*h*m-d*f*u,this._w=c*h*u+d*f*m;break;case"ZXY":this._x=d*h*u-c*f*m,this._y=c*f*u+d*h*m,this._z=c*h*m+d*f*u,this._w=c*h*u-d*f*m;break;case"ZYX":this._x=d*h*u-c*f*m,this._y=c*f*u+d*h*m,this._z=c*h*m-d*f*u,this._w=c*h*u+d*f*m;break;case"YZX":this._x=d*h*u+c*f*m,this._y=c*f*u+d*h*m,this._z=c*h*m-d*f*u,this._w=c*h*u-d*f*m;break;case"XZY":this._x=d*h*u-c*f*m,this._y=c*f*u-d*h*m,this._z=c*h*m+d*f*u,this._w=c*h*u+d*f*m;break;default:console.warn("THREE.Quaternion: .setFromEuler() encountered an unknown order: "+o)}return e===!0&&this._onChangeCallback(),this}setFromAxisAngle(t,e){let n=e/2,i=Math.sin(n);return this._x=t.x*i,this._y=t.y*i,this._z=t.z*i,this._w=Math.cos(n),this._onChangeCallback(),this}setFromRotationMatrix(t){let e=t.elements,n=e[0],i=e[4],r=e[8],o=e[1],a=e[5],l=e[9],c=e[2],h=e[6],u=e[10],d=n+a+u;if(d>0){let f=.5/Math.sqrt(d+1);this._w=.25/f,this._x=(h-l)*f,this._y=(r-c)*f,this._z=(o-i)*f}else if(n>a&&n>u){let f=2*Math.sqrt(1+n-a-u);this._w=(h-l)/f,this._x=.25*f,this._y=(i+o)/f,this._z=(r+c)/f}else if(a>u){let f=2*Math.sqrt(1+a-n-u);this._w=(r-c)/f,this._x=(i+o)/f,this._y=.25*f,this._z=(l+h)/f}else{let f=2*Math.sqrt(1+u-n-a);this._w=(o-i)/f,this._x=(r+c)/f,this._y=(l+h)/f,this._z=.25*f}return this._onChangeCallback(),this}setFromUnitVectors(t,e){let n=t.dot(e)+1;return n<Number.EPSILON?(n=0,Math.abs(t.x)>Math.abs(t.z)?(this._x=-t.y,this._y=t.x,this._z=0,this._w=n):(this._x=0,this._y=-t.z,this._z=t.y,this._w=n)):(this._x=t.y*e.z-t.z*e.y,this._y=t.z*e.x-t.x*e.z,this._z=t.x*e.y-t.y*e.x,this._w=n),this.normalize()}angleTo(t){return 2*Math.acos(Math.abs(He(this.dot(t),-1,1)))}rotateTowards(t,e){let n=this.angleTo(t);if(n===0)return this;let i=Math.min(1,e/n);return this.slerp(t,i),this}identity(){return this.set(0,0,0,1)}invert(){return this.conjugate()}conjugate(){return this._x*=-1,this._y*=-1,this._z*=-1,this._onChangeCallback(),this}dot(t){return this._x*t._x+this._y*t._y+this._z*t._z+this._w*t._w}lengthSq(){return this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w}length(){return Math.sqrt(this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w)}normalize(){let t=this.length();return t===0?(this._x=0,this._y=0,this._z=0,this._w=1):(t=1/t,this._x=this._x*t,this._y=this._y*t,this._z=this._z*t,this._w=this._w*t),this._onChangeCallback(),this}multiply(t){return this.multiplyQuaternions(this,t)}premultiply(t){return this.multiplyQuaternions(t,this)}multiplyQuaternions(t,e){let n=t._x,i=t._y,r=t._z,o=t._w,a=e._x,l=e._y,c=e._z,h=e._w;return this._x=n*h+o*a+i*c-r*l,this._y=i*h+o*l+r*a-n*c,this._z=r*h+o*c+n*l-i*a,this._w=o*h-n*a-i*l-r*c,this._onChangeCallback(),this}slerp(t,e){if(e===0)return this;if(e===1)return this.copy(t);let n=this._x,i=this._y,r=this._z,o=this._w,a=o*t._w+n*t._x+i*t._y+r*t._z;if(a<0?(this._w=-t._w,this._x=-t._x,this._y=-t._y,this._z=-t._z,a=-a):this.copy(t),a>=1)return this._w=o,this._x=n,this._y=i,this._z=r,this;let l=1-a*a;if(l<=Number.EPSILON){let f=1-e;return this._w=f*o+e*this._w,this._x=f*n+e*this._x,this._y=f*i+e*this._y,this._z=f*r+e*this._z,this.normalize(),this}let c=Math.sqrt(l),h=Math.atan2(c,a),u=Math.sin((1-e)*h)/c,d=Math.sin(e*h)/c;return this._w=o*u+this._w*d,this._x=n*u+this._x*d,this._y=i*u+this._y*d,this._z=r*u+this._z*d,this._onChangeCallback(),this}slerpQuaternions(t,e,n){return this.copy(t).slerp(e,n)}random(){let t=2*Math.PI*Math.random(),e=2*Math.PI*Math.random(),n=Math.random(),i=Math.sqrt(1-n),r=Math.sqrt(n);return this.set(i*Math.sin(t),i*Math.cos(t),r*Math.sin(e),r*Math.cos(e))}equals(t){return t._x===this._x&&t._y===this._y&&t._z===this._z&&t._w===this._w}fromArray(t,e=0){return this._x=t[e],this._y=t[e+1],this._z=t[e+2],this._w=t[e+3],this._onChangeCallback(),this}toArray(t=[],e=0){return t[e]=this._x,t[e+1]=this._y,t[e+2]=this._z,t[e+3]=this._w,t}fromBufferAttribute(t,e){return this._x=t.getX(e),this._y=t.getY(e),this._z=t.getZ(e),this._w=t.getW(e),this._onChangeCallback(),this}toJSON(){return this.toArray()}_onChange(t){return this._onChangeCallback=t,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._w}},w=class s{constructor(t=0,e=0,n=0){s.prototype.isVector3=!0,this.x=t,this.y=e,this.z=n}set(t,e,n){return n===void 0&&(n=this.z),this.x=t,this.y=e,this.z=n,this}setScalar(t){return this.x=t,this.y=t,this.z=t,this}setX(t){return this.x=t,this}setY(t){return this.y=t,this}setZ(t){return this.z=t,this}setComponent(t,e){switch(t){case 0:this.x=e;break;case 1:this.y=e;break;case 2:this.z=e;break;default:throw new Error("index is out of range: "+t)}return this}getComponent(t){switch(t){case 0:return this.x;case 1:return this.y;case 2:return this.z;default:throw new Error("index is out of range: "+t)}}clone(){return new this.constructor(this.x,this.y,this.z)}copy(t){return this.x=t.x,this.y=t.y,this.z=t.z,this}add(t){return this.x+=t.x,this.y+=t.y,this.z+=t.z,this}addScalar(t){return this.x+=t,this.y+=t,this.z+=t,this}addVectors(t,e){return this.x=t.x+e.x,this.y=t.y+e.y,this.z=t.z+e.z,this}addScaledVector(t,e){return this.x+=t.x*e,this.y+=t.y*e,this.z+=t.z*e,this}sub(t){return this.x-=t.x,this.y-=t.y,this.z-=t.z,this}subScalar(t){return this.x-=t,this.y-=t,this.z-=t,this}subVectors(t,e){return this.x=t.x-e.x,this.y=t.y-e.y,this.z=t.z-e.z,this}multiply(t){return this.x*=t.x,this.y*=t.y,this.z*=t.z,this}multiplyScalar(t){return this.x*=t,this.y*=t,this.z*=t,this}multiplyVectors(t,e){return this.x=t.x*e.x,this.y=t.y*e.y,this.z=t.z*e.z,this}applyEuler(t){return this.applyQuaternion(op.setFromEuler(t))}applyAxisAngle(t,e){return this.applyQuaternion(op.setFromAxisAngle(t,e))}applyMatrix3(t){let e=this.x,n=this.y,i=this.z,r=t.elements;return this.x=r[0]*e+r[3]*n+r[6]*i,this.y=r[1]*e+r[4]*n+r[7]*i,this.z=r[2]*e+r[5]*n+r[8]*i,this}applyNormalMatrix(t){return this.applyMatrix3(t).normalize()}applyMatrix4(t){let e=this.x,n=this.y,i=this.z,r=t.elements,o=1/(r[3]*e+r[7]*n+r[11]*i+r[15]);return this.x=(r[0]*e+r[4]*n+r[8]*i+r[12])*o,this.y=(r[1]*e+r[5]*n+r[9]*i+r[13])*o,this.z=(r[2]*e+r[6]*n+r[10]*i+r[14])*o,this}applyQuaternion(t){let e=this.x,n=this.y,i=this.z,r=t.x,o=t.y,a=t.z,l=t.w,c=2*(o*i-a*n),h=2*(a*e-r*i),u=2*(r*n-o*e);return this.x=e+l*c+o*u-a*h,this.y=n+l*h+a*c-r*u,this.z=i+l*u+r*h-o*c,this}project(t){return this.applyMatrix4(t.matrixWorldInverse).applyMatrix4(t.projectionMatrix)}unproject(t){return this.applyMatrix4(t.projectionMatrixInverse).applyMatrix4(t.matrixWorld)}transformDirection(t){let e=this.x,n=this.y,i=this.z,r=t.elements;return this.x=r[0]*e+r[4]*n+r[8]*i,this.y=r[1]*e+r[5]*n+r[9]*i,this.z=r[2]*e+r[6]*n+r[10]*i,this.normalize()}divide(t){return this.x/=t.x,this.y/=t.y,this.z/=t.z,this}divideScalar(t){return this.multiplyScalar(1/t)}min(t){return this.x=Math.min(this.x,t.x),this.y=Math.min(this.y,t.y),this.z=Math.min(this.z,t.z),this}max(t){return this.x=Math.max(this.x,t.x),this.y=Math.max(this.y,t.y),this.z=Math.max(this.z,t.z),this}clamp(t,e){return this.x=Math.max(t.x,Math.min(e.x,this.x)),this.y=Math.max(t.y,Math.min(e.y,this.y)),this.z=Math.max(t.z,Math.min(e.z,this.z)),this}clampScalar(t,e){return this.x=Math.max(t,Math.min(e,this.x)),this.y=Math.max(t,Math.min(e,this.y)),this.z=Math.max(t,Math.min(e,this.z)),this}clampLength(t,e){let n=this.length();return this.divideScalar(n||1).multiplyScalar(Math.max(t,Math.min(e,n)))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this}dot(t){return this.x*t.x+this.y*t.y+this.z*t.z}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)}normalize(){return this.divideScalar(this.length()||1)}setLength(t){return this.normalize().multiplyScalar(t)}lerp(t,e){return this.x+=(t.x-this.x)*e,this.y+=(t.y-this.y)*e,this.z+=(t.z-this.z)*e,this}lerpVectors(t,e,n){return this.x=t.x+(e.x-t.x)*n,this.y=t.y+(e.y-t.y)*n,this.z=t.z+(e.z-t.z)*n,this}cross(t){return this.crossVectors(this,t)}crossVectors(t,e){let n=t.x,i=t.y,r=t.z,o=e.x,a=e.y,l=e.z;return this.x=i*l-r*a,this.y=r*o-n*l,this.z=n*a-i*o,this}projectOnVector(t){let e=t.lengthSq();if(e===0)return this.set(0,0,0);let n=t.dot(this)/e;return this.copy(t).multiplyScalar(n)}projectOnPlane(t){return nu.copy(this).projectOnVector(t),this.sub(nu)}reflect(t){return this.sub(nu.copy(t).multiplyScalar(2*this.dot(t)))}angleTo(t){let e=Math.sqrt(this.lengthSq()*t.lengthSq());if(e===0)return Math.PI/2;let n=this.dot(t)/e;return Math.acos(He(n,-1,1))}distanceTo(t){return Math.sqrt(this.distanceToSquared(t))}distanceToSquared(t){let e=this.x-t.x,n=this.y-t.y,i=this.z-t.z;return e*e+n*n+i*i}manhattanDistanceTo(t){return Math.abs(this.x-t.x)+Math.abs(this.y-t.y)+Math.abs(this.z-t.z)}setFromSpherical(t){return this.setFromSphericalCoords(t.radius,t.phi,t.theta)}setFromSphericalCoords(t,e,n){let i=Math.sin(e)*t;return this.x=i*Math.sin(n),this.y=Math.cos(e)*t,this.z=i*Math.cos(n),this}setFromCylindrical(t){return this.setFromCylindricalCoords(t.radius,t.theta,t.y)}setFromCylindricalCoords(t,e,n){return this.x=t*Math.sin(e),this.y=n,this.z=t*Math.cos(e),this}setFromMatrixPosition(t){let e=t.elements;return this.x=e[12],this.y=e[13],this.z=e[14],this}setFromMatrixScale(t){let e=this.setFromMatrixColumn(t,0).length(),n=this.setFromMatrixColumn(t,1).length(),i=this.setFromMatrixColumn(t,2).length();return this.x=e,this.y=n,this.z=i,this}setFromMatrixColumn(t,e){return this.fromArray(t.elements,e*4)}setFromMatrix3Column(t,e){return this.fromArray(t.elements,e*3)}setFromEuler(t){return this.x=t._x,this.y=t._y,this.z=t._z,this}setFromColor(t){return this.x=t.r,this.y=t.g,this.z=t.b,this}equals(t){return t.x===this.x&&t.y===this.y&&t.z===this.z}fromArray(t,e=0){return this.x=t[e],this.y=t[e+1],this.z=t[e+2],this}toArray(t=[],e=0){return t[e]=this.x,t[e+1]=this.y,t[e+2]=this.z,t}fromBufferAttribute(t,e){return this.x=t.getX(e),this.y=t.getY(e),this.z=t.getZ(e),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this}randomDirection(){let t=Math.random()*Math.PI*2,e=Math.random()*2-1,n=Math.sqrt(1-e*e);return this.x=n*Math.cos(t),this.y=e,this.z=n*Math.sin(t),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z}},nu=new w,op=new en,un=class{constructor(t=new w(1/0,1/0,1/0),e=new w(-1/0,-1/0,-1/0)){this.isBox3=!0,this.min=t,this.max=e}set(t,e){return this.min.copy(t),this.max.copy(e),this}setFromArray(t){this.makeEmpty();for(let e=0,n=t.length;e<n;e+=3)this.expandByPoint(ti.fromArray(t,e));return this}setFromBufferAttribute(t){this.makeEmpty();for(let e=0,n=t.count;e<n;e++)this.expandByPoint(ti.fromBufferAttribute(t,e));return this}setFromPoints(t){this.makeEmpty();for(let e=0,n=t.length;e<n;e++)this.expandByPoint(t[e]);return this}setFromCenterAndSize(t,e){let n=ti.copy(e).multiplyScalar(.5);return this.min.copy(t).sub(n),this.max.copy(t).add(n),this}setFromObject(t,e=!1){return this.makeEmpty(),this.expandByObject(t,e)}clone(){return new this.constructor().copy(this)}copy(t){return this.min.copy(t.min),this.max.copy(t.max),this}makeEmpty(){return this.min.x=this.min.y=this.min.z=1/0,this.max.x=this.max.y=this.max.z=-1/0,this}isEmpty(){return this.max.x<this.min.x||this.max.y<this.min.y||this.max.z<this.min.z}getCenter(t){return this.isEmpty()?t.set(0,0,0):t.addVectors(this.min,this.max).multiplyScalar(.5)}getSize(t){return this.isEmpty()?t.set(0,0,0):t.subVectors(this.max,this.min)}expandByPoint(t){return this.min.min(t),this.max.max(t),this}expandByVector(t){return this.min.sub(t),this.max.add(t),this}expandByScalar(t){return this.min.addScalar(-t),this.max.addScalar(t),this}expandByObject(t,e=!1){t.updateWorldMatrix(!1,!1);let n=t.geometry;if(n!==void 0){let r=n.getAttribute("position");if(e===!0&&r!==void 0&&t.isInstancedMesh!==!0)for(let o=0,a=r.count;o<a;o++)t.isMesh===!0?t.getVertexPosition(o,ti):ti.fromBufferAttribute(r,o),ti.applyMatrix4(t.matrixWorld),this.expandByPoint(ti);else t.boundingBox!==void 0?(t.boundingBox===null&&t.computeBoundingBox(),ja.copy(t.boundingBox)):(n.boundingBox===null&&n.computeBoundingBox(),ja.copy(n.boundingBox)),ja.applyMatrix4(t.matrixWorld),this.union(ja)}let i=t.children;for(let r=0,o=i.length;r<o;r++)this.expandByObject(i[r],e);return this}containsPoint(t){return t.x>=this.min.x&&t.x<=this.max.x&&t.y>=this.min.y&&t.y<=this.max.y&&t.z>=this.min.z&&t.z<=this.max.z}containsBox(t){return this.min.x<=t.min.x&&t.max.x<=this.max.x&&this.min.y<=t.min.y&&t.max.y<=this.max.y&&this.min.z<=t.min.z&&t.max.z<=this.max.z}getParameter(t,e){return e.set((t.x-this.min.x)/(this.max.x-this.min.x),(t.y-this.min.y)/(this.max.y-this.min.y),(t.z-this.min.z)/(this.max.z-this.min.z))}intersectsBox(t){return t.max.x>=this.min.x&&t.min.x<=this.max.x&&t.max.y>=this.min.y&&t.min.y<=this.max.y&&t.max.z>=this.min.z&&t.min.z<=this.max.z}intersectsSphere(t){return this.clampPoint(t.center,ti),ti.distanceToSquared(t.center)<=t.radius*t.radius}intersectsPlane(t){let e,n;return t.normal.x>0?(e=t.normal.x*this.min.x,n=t.normal.x*this.max.x):(e=t.normal.x*this.max.x,n=t.normal.x*this.min.x),t.normal.y>0?(e+=t.normal.y*this.min.y,n+=t.normal.y*this.max.y):(e+=t.normal.y*this.max.y,n+=t.normal.y*this.min.y),t.normal.z>0?(e+=t.normal.z*this.min.z,n+=t.normal.z*this.max.z):(e+=t.normal.z*this.max.z,n+=t.normal.z*this.min.z),e<=-t.constant&&n>=-t.constant}intersectsTriangle(t){if(this.isEmpty())return!1;this.getCenter(Co),Qa.subVectors(this.max,Co),Sr.subVectors(t.a,Co),Er.subVectors(t.b,Co),Tr.subVectors(t.c,Co),hs.subVectors(Er,Sr),us.subVectors(Tr,Er),Is.subVectors(Sr,Tr);let e=[0,-hs.z,hs.y,0,-us.z,us.y,0,-Is.z,Is.y,hs.z,0,-hs.x,us.z,0,-us.x,Is.z,0,-Is.x,-hs.y,hs.x,0,-us.y,us.x,0,-Is.y,Is.x,0];return!iu(e,Sr,Er,Tr,Qa)||(e=[1,0,0,0,1,0,0,0,1],!iu(e,Sr,Er,Tr,Qa))?!1:($a.crossVectors(hs,us),e=[$a.x,$a.y,$a.z],iu(e,Sr,Er,Tr,Qa))}clampPoint(t,e){return e.copy(t).clamp(this.min,this.max)}distanceToPoint(t){return this.clampPoint(t,ti).distanceTo(t)}getBoundingSphere(t){return this.isEmpty()?t.makeEmpty():(this.getCenter(t.center),t.radius=this.getSize(ti).length()*.5),t}intersect(t){return this.min.max(t.min),this.max.min(t.max),this.isEmpty()&&this.makeEmpty(),this}union(t){return this.min.min(t.min),this.max.max(t.max),this}applyMatrix4(t){return this.isEmpty()?this:(Pi[0].set(this.min.x,this.min.y,this.min.z).applyMatrix4(t),Pi[1].set(this.min.x,this.min.y,this.max.z).applyMatrix4(t),Pi[2].set(this.min.x,this.max.y,this.min.z).applyMatrix4(t),Pi[3].set(this.min.x,this.max.y,this.max.z).applyMatrix4(t),Pi[4].set(this.max.x,this.min.y,this.min.z).applyMatrix4(t),Pi[5].set(this.max.x,this.min.y,this.max.z).applyMatrix4(t),Pi[6].set(this.max.x,this.max.y,this.min.z).applyMatrix4(t),Pi[7].set(this.max.x,this.max.y,this.max.z).applyMatrix4(t),this.setFromPoints(Pi),this)}translate(t){return this.min.add(t),this.max.add(t),this}equals(t){return t.min.equals(this.min)&&t.max.equals(this.max)}},Pi=[new w,new w,new w,new w,new w,new w,new w,new w],ti=new w,ja=new un,Sr=new w,Er=new w,Tr=new w,hs=new w,us=new w,Is=new w,Co=new w,Qa=new w,$a=new w,Ds=new w;function iu(s,t,e,n,i){for(let r=0,o=s.length-3;r<=o;r+=3){Ds.fromArray(s,r);let a=i.x*Math.abs(Ds.x)+i.y*Math.abs(Ds.y)+i.z*Math.abs(Ds.z),l=t.dot(Ds),c=e.dot(Ds),h=n.dot(Ds);if(Math.max(-Math.max(l,c,h),Math.min(l,c,h))>a)return!1}return!0}var Zx=new un,Po=new w,su=new w,an=class{constructor(t=new w,e=-1){this.isSphere=!0,this.center=t,this.radius=e}set(t,e){return this.center.copy(t),this.radius=e,this}setFromPoints(t,e){let n=this.center;e!==void 0?n.copy(e):Zx.setFromPoints(t).getCenter(n);let i=0;for(let r=0,o=t.length;r<o;r++)i=Math.max(i,n.distanceToSquared(t[r]));return this.radius=Math.sqrt(i),this}copy(t){return this.center.copy(t.center),this.radius=t.radius,this}isEmpty(){return this.radius<0}makeEmpty(){return this.center.set(0,0,0),this.radius=-1,this}containsPoint(t){return t.distanceToSquared(this.center)<=this.radius*this.radius}distanceToPoint(t){return t.distanceTo(this.center)-this.radius}intersectsSphere(t){let e=this.radius+t.radius;return t.center.distanceToSquared(this.center)<=e*e}intersectsBox(t){return t.intersectsSphere(this)}intersectsPlane(t){return Math.abs(t.distanceToPoint(this.center))<=this.radius}clampPoint(t,e){let n=this.center.distanceToSquared(t);return e.copy(t),n>this.radius*this.radius&&(e.sub(this.center).normalize(),e.multiplyScalar(this.radius).add(this.center)),e}getBoundingBox(t){return this.isEmpty()?(t.makeEmpty(),t):(t.set(this.center,this.center),t.expandByScalar(this.radius),t)}applyMatrix4(t){return this.center.applyMatrix4(t),this.radius=this.radius*t.getMaxScaleOnAxis(),this}translate(t){return this.center.add(t),this}expandByPoint(t){if(this.isEmpty())return this.center.copy(t),this.radius=0,this;Po.subVectors(t,this.center);let e=Po.lengthSq();if(e>this.radius*this.radius){let n=Math.sqrt(e),i=(n-this.radius)*.5;this.center.addScaledVector(Po,i/n),this.radius+=i}return this}union(t){return t.isEmpty()?this:this.isEmpty()?(this.copy(t),this):(this.center.equals(t.center)===!0?this.radius=Math.max(this.radius,t.radius):(su.subVectors(t.center,this.center).setLength(t.radius),this.expandByPoint(Po.copy(t.center).add(su)),this.expandByPoint(Po.copy(t.center).sub(su))),this)}equals(t){return t.center.equals(this.center)&&t.radius===this.radius}clone(){return new this.constructor().copy(this)}},Ii=new w,ru=new w,tl=new w,ds=new w,ou=new w,el=new w,au=new w,gi=class{constructor(t=new w,e=new w(0,0,-1)){this.origin=t,this.direction=e}set(t,e){return this.origin.copy(t),this.direction.copy(e),this}copy(t){return this.origin.copy(t.origin),this.direction.copy(t.direction),this}at(t,e){return e.copy(this.origin).addScaledVector(this.direction,t)}lookAt(t){return this.direction.copy(t).sub(this.origin).normalize(),this}recast(t){return this.origin.copy(this.at(t,Ii)),this}closestPointToPoint(t,e){e.subVectors(t,this.origin);let n=e.dot(this.direction);return n<0?e.copy(this.origin):e.copy(this.origin).addScaledVector(this.direction,n)}distanceToPoint(t){return Math.sqrt(this.distanceSqToPoint(t))}distanceSqToPoint(t){let e=Ii.subVectors(t,this.origin).dot(this.direction);return e<0?this.origin.distanceToSquared(t):(Ii.copy(this.origin).addScaledVector(this.direction,e),Ii.distanceToSquared(t))}distanceSqToSegment(t,e,n,i){ru.copy(t).add(e).multiplyScalar(.5),tl.copy(e).sub(t).normalize(),ds.copy(this.origin).sub(ru);let r=t.distanceTo(e)*.5,o=-this.direction.dot(tl),a=ds.dot(this.direction),l=-ds.dot(tl),c=ds.lengthSq(),h=Math.abs(1-o*o),u,d,f,m;if(h>0)if(u=o*l-a,d=o*a-l,m=r*h,u>=0)if(d>=-m)if(d<=m){let x=1/h;u*=x,d*=x,f=u*(u+o*d+2*a)+d*(o*u+d+2*l)+c}else d=r,u=Math.max(0,-(o*d+a)),f=-u*u+d*(d+2*l)+c;else d=-r,u=Math.max(0,-(o*d+a)),f=-u*u+d*(d+2*l)+c;else d<=-m?(u=Math.max(0,-(-o*r+a)),d=u>0?-r:Math.min(Math.max(-r,-l),r),f=-u*u+d*(d+2*l)+c):d<=m?(u=0,d=Math.min(Math.max(-r,-l),r),f=d*(d+2*l)+c):(u=Math.max(0,-(o*r+a)),d=u>0?r:Math.min(Math.max(-r,-l),r),f=-u*u+d*(d+2*l)+c);else d=o>0?-r:r,u=Math.max(0,-(o*d+a)),f=-u*u+d*(d+2*l)+c;return n&&n.copy(this.origin).addScaledVector(this.direction,u),i&&i.copy(ru).addScaledVector(tl,d),f}intersectSphere(t,e){Ii.subVectors(t.center,this.origin);let n=Ii.dot(this.direction),i=Ii.dot(Ii)-n*n,r=t.radius*t.radius;if(i>r)return null;let o=Math.sqrt(r-i),a=n-o,l=n+o;return l<0?null:a<0?this.at(l,e):this.at(a,e)}intersectsSphere(t){return this.distanceSqToPoint(t.center)<=t.radius*t.radius}distanceToPlane(t){let e=t.normal.dot(this.direction);if(e===0)return t.distanceToPoint(this.origin)===0?0:null;let n=-(this.origin.dot(t.normal)+t.constant)/e;return n>=0?n:null}intersectPlane(t,e){let n=this.distanceToPlane(t);return n===null?null:this.at(n,e)}intersectsPlane(t){let e=t.distanceToPoint(this.origin);return e===0||t.normal.dot(this.direction)*e<0}intersectBox(t,e){let n,i,r,o,a,l,c=1/this.direction.x,h=1/this.direction.y,u=1/this.direction.z,d=this.origin;return c>=0?(n=(t.min.x-d.x)*c,i=(t.max.x-d.x)*c):(n=(t.max.x-d.x)*c,i=(t.min.x-d.x)*c),h>=0?(r=(t.min.y-d.y)*h,o=(t.max.y-d.y)*h):(r=(t.max.y-d.y)*h,o=(t.min.y-d.y)*h),n>o||r>i||((r>n||isNaN(n))&&(n=r),(o<i||isNaN(i))&&(i=o),u>=0?(a=(t.min.z-d.z)*u,l=(t.max.z-d.z)*u):(a=(t.max.z-d.z)*u,l=(t.min.z-d.z)*u),n>l||a>i)||((a>n||n!==n)&&(n=a),(l<i||i!==i)&&(i=l),i<0)?null:this.at(n>=0?n:i,e)}intersectsBox(t){return this.intersectBox(t,Ii)!==null}intersectTriangle(t,e,n,i,r){ou.subVectors(e,t),el.subVectors(n,t),au.crossVectors(ou,el);let o=this.direction.dot(au),a;if(o>0){if(i)return null;a=1}else if(o<0)a=-1,o=-o;else return null;ds.subVectors(this.origin,t);let l=a*this.direction.dot(el.crossVectors(ds,el));if(l<0)return null;let c=a*this.direction.dot(ou.cross(ds));if(c<0||l+c>o)return null;let h=-a*ds.dot(au);return h<0?null:this.at(h/o,r)}applyMatrix4(t){return this.origin.applyMatrix4(t),this.direction.transformDirection(t),this}equals(t){return t.origin.equals(this.origin)&&t.direction.equals(this.direction)}clone(){return new this.constructor().copy(this)}},Xt=class s{constructor(t,e,n,i,r,o,a,l,c,h,u,d,f,m,x,g){s.prototype.isMatrix4=!0,this.elements=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],t!==void 0&&this.set(t,e,n,i,r,o,a,l,c,h,u,d,f,m,x,g)}set(t,e,n,i,r,o,a,l,c,h,u,d,f,m,x,g){let p=this.elements;return p[0]=t,p[4]=e,p[8]=n,p[12]=i,p[1]=r,p[5]=o,p[9]=a,p[13]=l,p[2]=c,p[6]=h,p[10]=u,p[14]=d,p[3]=f,p[7]=m,p[11]=x,p[15]=g,this}identity(){return this.set(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1),this}clone(){return new s().fromArray(this.elements)}copy(t){let e=this.elements,n=t.elements;return e[0]=n[0],e[1]=n[1],e[2]=n[2],e[3]=n[3],e[4]=n[4],e[5]=n[5],e[6]=n[6],e[7]=n[7],e[8]=n[8],e[9]=n[9],e[10]=n[10],e[11]=n[11],e[12]=n[12],e[13]=n[13],e[14]=n[14],e[15]=n[15],this}copyPosition(t){let e=this.elements,n=t.elements;return e[12]=n[12],e[13]=n[13],e[14]=n[14],this}setFromMatrix3(t){let e=t.elements;return this.set(e[0],e[3],e[6],0,e[1],e[4],e[7],0,e[2],e[5],e[8],0,0,0,0,1),this}extractBasis(t,e,n){return t.setFromMatrixColumn(this,0),e.setFromMatrixColumn(this,1),n.setFromMatrixColumn(this,2),this}makeBasis(t,e,n){return this.set(t.x,e.x,n.x,0,t.y,e.y,n.y,0,t.z,e.z,n.z,0,0,0,0,1),this}extractRotation(t){let e=this.elements,n=t.elements,i=1/wr.setFromMatrixColumn(t,0).length(),r=1/wr.setFromMatrixColumn(t,1).length(),o=1/wr.setFromMatrixColumn(t,2).length();return e[0]=n[0]*i,e[1]=n[1]*i,e[2]=n[2]*i,e[3]=0,e[4]=n[4]*r,e[5]=n[5]*r,e[6]=n[6]*r,e[7]=0,e[8]=n[8]*o,e[9]=n[9]*o,e[10]=n[10]*o,e[11]=0,e[12]=0,e[13]=0,e[14]=0,e[15]=1,this}makeRotationFromEuler(t){let e=this.elements,n=t.x,i=t.y,r=t.z,o=Math.cos(n),a=Math.sin(n),l=Math.cos(i),c=Math.sin(i),h=Math.cos(r),u=Math.sin(r);if(t.order==="XYZ"){let d=o*h,f=o*u,m=a*h,x=a*u;e[0]=l*h,e[4]=-l*u,e[8]=c,e[1]=f+m*c,e[5]=d-x*c,e[9]=-a*l,e[2]=x-d*c,e[6]=m+f*c,e[10]=o*l}else if(t.order==="YXZ"){let d=l*h,f=l*u,m=c*h,x=c*u;e[0]=d+x*a,e[4]=m*a-f,e[8]=o*c,e[1]=o*u,e[5]=o*h,e[9]=-a,e[2]=f*a-m,e[6]=x+d*a,e[10]=o*l}else if(t.order==="ZXY"){let d=l*h,f=l*u,m=c*h,x=c*u;e[0]=d-x*a,e[4]=-o*u,e[8]=m+f*a,e[1]=f+m*a,e[5]=o*h,e[9]=x-d*a,e[2]=-o*c,e[6]=a,e[10]=o*l}else if(t.order==="ZYX"){let d=o*h,f=o*u,m=a*h,x=a*u;e[0]=l*h,e[4]=m*c-f,e[8]=d*c+x,e[1]=l*u,e[5]=x*c+d,e[9]=f*c-m,e[2]=-c,e[6]=a*l,e[10]=o*l}else if(t.order==="YZX"){let d=o*l,f=o*c,m=a*l,x=a*c;e[0]=l*h,e[4]=x-d*u,e[8]=m*u+f,e[1]=u,e[5]=o*h,e[9]=-a*h,e[2]=-c*h,e[6]=f*u+m,e[10]=d-x*u}else if(t.order==="XZY"){let d=o*l,f=o*c,m=a*l,x=a*c;e[0]=l*h,e[4]=-u,e[8]=c*h,e[1]=d*u+x,e[5]=o*h,e[9]=f*u-m,e[2]=m*u-f,e[6]=a*h,e[10]=x*u+d}return e[3]=0,e[7]=0,e[11]=0,e[12]=0,e[13]=0,e[14]=0,e[15]=1,this}makeRotationFromQuaternion(t){return this.compose(Jx,t,Kx)}lookAt(t,e,n){let i=this.elements;return Fn.subVectors(t,e),Fn.lengthSq()===0&&(Fn.z=1),Fn.normalize(),fs.crossVectors(n,Fn),fs.lengthSq()===0&&(Math.abs(n.z)===1?Fn.x+=1e-4:Fn.z+=1e-4,Fn.normalize(),fs.crossVectors(n,Fn)),fs.normalize(),nl.crossVectors(Fn,fs),i[0]=fs.x,i[4]=nl.x,i[8]=Fn.x,i[1]=fs.y,i[5]=nl.y,i[9]=Fn.y,i[2]=fs.z,i[6]=nl.z,i[10]=Fn.z,this}multiply(t){return this.multiplyMatrices(this,t)}premultiply(t){return this.multiplyMatrices(t,this)}multiplyMatrices(t,e){let n=t.elements,i=e.elements,r=this.elements,o=n[0],a=n[4],l=n[8],c=n[12],h=n[1],u=n[5],d=n[9],f=n[13],m=n[2],x=n[6],g=n[10],p=n[14],y=n[3],_=n[7],v=n[11],R=n[15],E=i[0],A=i[4],C=i[8],S=i[12],M=i[1],D=i[5],V=i[9],F=i[13],K=i[2],$=i[6],U=i[10],B=i[14],L=i[3],J=i[7],st=i[11],j=i[15];return r[0]=o*E+a*M+l*K+c*L,r[4]=o*A+a*D+l*$+c*J,r[8]=o*C+a*V+l*U+c*st,r[12]=o*S+a*F+l*B+c*j,r[1]=h*E+u*M+d*K+f*L,r[5]=h*A+u*D+d*$+f*J,r[9]=h*C+u*V+d*U+f*st,r[13]=h*S+u*F+d*B+f*j,r[2]=m*E+x*M+g*K+p*L,r[6]=m*A+x*D+g*$+p*J,r[10]=m*C+x*V+g*U+p*st,r[14]=m*S+x*F+g*B+p*j,r[3]=y*E+_*M+v*K+R*L,r[7]=y*A+_*D+v*$+R*J,r[11]=y*C+_*V+v*U+R*st,r[15]=y*S+_*F+v*B+R*j,this}multiplyScalar(t){let e=this.elements;return e[0]*=t,e[4]*=t,e[8]*=t,e[12]*=t,e[1]*=t,e[5]*=t,e[9]*=t,e[13]*=t,e[2]*=t,e[6]*=t,e[10]*=t,e[14]*=t,e[3]*=t,e[7]*=t,e[11]*=t,e[15]*=t,this}determinant(){let t=this.elements,e=t[0],n=t[4],i=t[8],r=t[12],o=t[1],a=t[5],l=t[9],c=t[13],h=t[2],u=t[6],d=t[10],f=t[14],m=t[3],x=t[7],g=t[11],p=t[15];return m*(+r*l*u-i*c*u-r*a*d+n*c*d+i*a*f-n*l*f)+x*(+e*l*f-e*c*d+r*o*d-i*o*f+i*c*h-r*l*h)+g*(+e*c*u-e*a*f-r*o*u+n*o*f+r*a*h-n*c*h)+p*(-i*a*h-e*l*u+e*a*d+i*o*u-n*o*d+n*l*h)}transpose(){let t=this.elements,e;return e=t[1],t[1]=t[4],t[4]=e,e=t[2],t[2]=t[8],t[8]=e,e=t[6],t[6]=t[9],t[9]=e,e=t[3],t[3]=t[12],t[12]=e,e=t[7],t[7]=t[13],t[13]=e,e=t[11],t[11]=t[14],t[14]=e,this}setPosition(t,e,n){let i=this.elements;return t.isVector3?(i[12]=t.x,i[13]=t.y,i[14]=t.z):(i[12]=t,i[13]=e,i[14]=n),this}invert(){let t=this.elements,e=t[0],n=t[1],i=t[2],r=t[3],o=t[4],a=t[5],l=t[6],c=t[7],h=t[8],u=t[9],d=t[10],f=t[11],m=t[12],x=t[13],g=t[14],p=t[15],y=u*g*c-x*d*c+x*l*f-a*g*f-u*l*p+a*d*p,_=m*d*c-h*g*c-m*l*f+o*g*f+h*l*p-o*d*p,v=h*x*c-m*u*c+m*a*f-o*x*f-h*a*p+o*u*p,R=m*u*l-h*x*l-m*a*d+o*x*d+h*a*g-o*u*g,E=e*y+n*_+i*v+r*R;if(E===0)return this.set(0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0);let A=1/E;return t[0]=y*A,t[1]=(x*d*r-u*g*r-x*i*f+n*g*f+u*i*p-n*d*p)*A,t[2]=(a*g*r-x*l*r+x*i*c-n*g*c-a*i*p+n*l*p)*A,t[3]=(u*l*r-a*d*r-u*i*c+n*d*c+a*i*f-n*l*f)*A,t[4]=_*A,t[5]=(h*g*r-m*d*r+m*i*f-e*g*f-h*i*p+e*d*p)*A,t[6]=(m*l*r-o*g*r-m*i*c+e*g*c+o*i*p-e*l*p)*A,t[7]=(o*d*r-h*l*r+h*i*c-e*d*c-o*i*f+e*l*f)*A,t[8]=v*A,t[9]=(m*u*r-h*x*r-m*n*f+e*x*f+h*n*p-e*u*p)*A,t[10]=(o*x*r-m*a*r+m*n*c-e*x*c-o*n*p+e*a*p)*A,t[11]=(h*a*r-o*u*r-h*n*c+e*u*c+o*n*f-e*a*f)*A,t[12]=R*A,t[13]=(h*x*i-m*u*i+m*n*d-e*x*d-h*n*g+e*u*g)*A,t[14]=(m*a*i-o*x*i-m*n*l+e*x*l+o*n*g-e*a*g)*A,t[15]=(o*u*i-h*a*i+h*n*l-e*u*l-o*n*d+e*a*d)*A,this}scale(t){let e=this.elements,n=t.x,i=t.y,r=t.z;return e[0]*=n,e[4]*=i,e[8]*=r,e[1]*=n,e[5]*=i,e[9]*=r,e[2]*=n,e[6]*=i,e[10]*=r,e[3]*=n,e[7]*=i,e[11]*=r,this}getMaxScaleOnAxis(){let t=this.elements,e=t[0]*t[0]+t[1]*t[1]+t[2]*t[2],n=t[4]*t[4]+t[5]*t[5]+t[6]*t[6],i=t[8]*t[8]+t[9]*t[9]+t[10]*t[10];return Math.sqrt(Math.max(e,n,i))}makeTranslation(t,e,n){return t.isVector3?this.set(1,0,0,t.x,0,1,0,t.y,0,0,1,t.z,0,0,0,1):this.set(1,0,0,t,0,1,0,e,0,0,1,n,0,0,0,1),this}makeRotationX(t){let e=Math.cos(t),n=Math.sin(t);return this.set(1,0,0,0,0,e,-n,0,0,n,e,0,0,0,0,1),this}makeRotationY(t){let e=Math.cos(t),n=Math.sin(t);return this.set(e,0,n,0,0,1,0,0,-n,0,e,0,0,0,0,1),this}makeRotationZ(t){let e=Math.cos(t),n=Math.sin(t);return this.set(e,-n,0,0,n,e,0,0,0,0,1,0,0,0,0,1),this}makeRotationAxis(t,e){let n=Math.cos(e),i=Math.sin(e),r=1-n,o=t.x,a=t.y,l=t.z,c=r*o,h=r*a;return this.set(c*o+n,c*a-i*l,c*l+i*a,0,c*a+i*l,h*a+n,h*l-i*o,0,c*l-i*a,h*l+i*o,r*l*l+n,0,0,0,0,1),this}makeScale(t,e,n){return this.set(t,0,0,0,0,e,0,0,0,0,n,0,0,0,0,1),this}makeShear(t,e,n,i,r,o){return this.set(1,n,r,0,t,1,o,0,e,i,1,0,0,0,0,1),this}compose(t,e,n){let i=this.elements,r=e._x,o=e._y,a=e._z,l=e._w,c=r+r,h=o+o,u=a+a,d=r*c,f=r*h,m=r*u,x=o*h,g=o*u,p=a*u,y=l*c,_=l*h,v=l*u,R=n.x,E=n.y,A=n.z;return i[0]=(1-(x+p))*R,i[1]=(f+v)*R,i[2]=(m-_)*R,i[3]=0,i[4]=(f-v)*E,i[5]=(1-(d+p))*E,i[6]=(g+y)*E,i[7]=0,i[8]=(m+_)*A,i[9]=(g-y)*A,i[10]=(1-(d+x))*A,i[11]=0,i[12]=t.x,i[13]=t.y,i[14]=t.z,i[15]=1,this}decompose(t,e,n){let i=this.elements,r=wr.set(i[0],i[1],i[2]).length(),o=wr.set(i[4],i[5],i[6]).length(),a=wr.set(i[8],i[9],i[10]).length();this.determinant()<0&&(r=-r),t.x=i[12],t.y=i[13],t.z=i[14],ei.copy(this);let c=1/r,h=1/o,u=1/a;return ei.elements[0]*=c,ei.elements[1]*=c,ei.elements[2]*=c,ei.elements[4]*=h,ei.elements[5]*=h,ei.elements[6]*=h,ei.elements[8]*=u,ei.elements[9]*=u,ei.elements[10]*=u,e.setFromRotationMatrix(ei),n.x=r,n.y=o,n.z=a,this}makePerspective(t,e,n,i,r,o,a=pi){let l=this.elements,c=2*r/(e-t),h=2*r/(n-i),u=(e+t)/(e-t),d=(n+i)/(n-i),f,m;if(a===pi)f=-(o+r)/(o-r),m=-2*o*r/(o-r);else if(a===aa)f=-o/(o-r),m=-o*r/(o-r);else throw new Error("THREE.Matrix4.makePerspective(): Invalid coordinate system: "+a);return l[0]=c,l[4]=0,l[8]=u,l[12]=0,l[1]=0,l[5]=h,l[9]=d,l[13]=0,l[2]=0,l[6]=0,l[10]=f,l[14]=m,l[3]=0,l[7]=0,l[11]=-1,l[15]=0,this}makeOrthographic(t,e,n,i,r,o,a=pi){let l=this.elements,c=1/(e-t),h=1/(n-i),u=1/(o-r),d=(e+t)*c,f=(n+i)*h,m,x;if(a===pi)m=(o+r)*u,x=-2*u;else if(a===aa)m=r*u,x=-1*u;else throw new Error("THREE.Matrix4.makeOrthographic(): Invalid coordinate system: "+a);return l[0]=2*c,l[4]=0,l[8]=0,l[12]=-d,l[1]=0,l[5]=2*h,l[9]=0,l[13]=-f,l[2]=0,l[6]=0,l[10]=x,l[14]=-m,l[3]=0,l[7]=0,l[11]=0,l[15]=1,this}equals(t){let e=this.elements,n=t.elements;for(let i=0;i<16;i++)if(e[i]!==n[i])return!1;return!0}fromArray(t,e=0){for(let n=0;n<16;n++)this.elements[n]=t[n+e];return this}toArray(t=[],e=0){let n=this.elements;return t[e]=n[0],t[e+1]=n[1],t[e+2]=n[2],t[e+3]=n[3],t[e+4]=n[4],t[e+5]=n[5],t[e+6]=n[6],t[e+7]=n[7],t[e+8]=n[8],t[e+9]=n[9],t[e+10]=n[10],t[e+11]=n[11],t[e+12]=n[12],t[e+13]=n[13],t[e+14]=n[14],t[e+15]=n[15],t}},wr=new w,ei=new Xt,Jx=new w(0,0,0),Kx=new w(1,1,1),fs=new w,nl=new w,Fn=new w,ap=new Xt,lp=new en,kn=class s{constructor(t=0,e=0,n=0,i=s.DEFAULT_ORDER){this.isEuler=!0,this._x=t,this._y=e,this._z=n,this._order=i}get x(){return this._x}set x(t){this._x=t,this._onChangeCallback()}get y(){return this._y}set y(t){this._y=t,this._onChangeCallback()}get z(){return this._z}set z(t){this._z=t,this._onChangeCallback()}get order(){return this._order}set order(t){this._order=t,this._onChangeCallback()}set(t,e,n,i=this._order){return this._x=t,this._y=e,this._z=n,this._order=i,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._order)}copy(t){return this._x=t._x,this._y=t._y,this._z=t._z,this._order=t._order,this._onChangeCallback(),this}setFromRotationMatrix(t,e=this._order,n=!0){let i=t.elements,r=i[0],o=i[4],a=i[8],l=i[1],c=i[5],h=i[9],u=i[2],d=i[6],f=i[10];switch(e){case"XYZ":this._y=Math.asin(He(a,-1,1)),Math.abs(a)<.9999999?(this._x=Math.atan2(-h,f),this._z=Math.atan2(-o,r)):(this._x=Math.atan2(d,c),this._z=0);break;case"YXZ":this._x=Math.asin(-He(h,-1,1)),Math.abs(h)<.9999999?(this._y=Math.atan2(a,f),this._z=Math.atan2(l,c)):(this._y=Math.atan2(-u,r),this._z=0);break;case"ZXY":this._x=Math.asin(He(d,-1,1)),Math.abs(d)<.9999999?(this._y=Math.atan2(-u,f),this._z=Math.atan2(-o,c)):(this._y=0,this._z=Math.atan2(l,r));break;case"ZYX":this._y=Math.asin(-He(u,-1,1)),Math.abs(u)<.9999999?(this._x=Math.atan2(d,f),this._z=Math.atan2(l,r)):(this._x=0,this._z=Math.atan2(-o,c));break;case"YZX":this._z=Math.asin(He(l,-1,1)),Math.abs(l)<.9999999?(this._x=Math.atan2(-h,c),this._y=Math.atan2(-u,r)):(this._x=0,this._y=Math.atan2(a,f));break;case"XZY":this._z=Math.asin(-He(o,-1,1)),Math.abs(o)<.9999999?(this._x=Math.atan2(d,c),this._y=Math.atan2(a,r)):(this._x=Math.atan2(-h,f),this._y=0);break;default:console.warn("THREE.Euler: .setFromRotationMatrix() encountered an unknown order: "+e)}return this._order=e,n===!0&&this._onChangeCallback(),this}setFromQuaternion(t,e,n){return ap.makeRotationFromQuaternion(t),this.setFromRotationMatrix(ap,e,n)}setFromVector3(t,e=this._order){return this.set(t.x,t.y,t.z,e)}reorder(t){return lp.setFromEuler(this),this.setFromQuaternion(lp,t)}equals(t){return t._x===this._x&&t._y===this._y&&t._z===this._z&&t._order===this._order}fromArray(t){return this._x=t[0],this._y=t[1],this._z=t[2],t[3]!==void 0&&(this._order=t[3]),this._onChangeCallback(),this}toArray(t=[],e=0){return t[e]=this._x,t[e+1]=this._y,t[e+2]=this._z,t[e+3]=this._order,t}_onChange(t){return this._onChangeCallback=t,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._order}};kn.DEFAULT_ORDER="XYZ";var Kr=class{constructor(){this.mask=1}set(t){this.mask=(1<<t|0)>>>0}enable(t){this.mask|=1<<t|0}enableAll(){this.mask=-1}toggle(t){this.mask^=1<<t|0}disable(t){this.mask&=~(1<<t|0)}disableAll(){this.mask=0}test(t){return(this.mask&t.mask)!==0}isEnabled(t){return(this.mask&(1<<t|0))!==0}},jx=0,cp=new w,Ar=new en,Di=new Xt,il=new w,Io=new w,Qx=new w,$x=new en,hp=new w(1,0,0),up=new w(0,1,0),dp=new w(0,0,1),fp={type:"added"},tv={type:"removed"},Rr={type:"childadded",child:null},lu={type:"childremoved",child:null},ye=class s extends Jn{constructor(){super(),this.isObject3D=!0,Object.defineProperty(this,"id",{value:jx++}),this.uuid=zn(),this.name="",this.type="Object3D",this.parent=null,this.children=[],this.up=s.DEFAULT_UP.clone();let t=new w,e=new kn,n=new en,i=new w(1,1,1);function r(){n.setFromEuler(e,!1)}function o(){e.setFromQuaternion(n,void 0,!1)}e._onChange(r),n._onChange(o),Object.defineProperties(this,{position:{configurable:!0,enumerable:!0,value:t},rotation:{configurable:!0,enumerable:!0,value:e},quaternion:{configurable:!0,enumerable:!0,value:n},scale:{configurable:!0,enumerable:!0,value:i},modelViewMatrix:{value:new Xt},normalMatrix:{value:new se}}),this.matrix=new Xt,this.matrixWorld=new Xt,this.matrixAutoUpdate=s.DEFAULT_MATRIX_AUTO_UPDATE,this.matrixWorldAutoUpdate=s.DEFAULT_MATRIX_WORLD_AUTO_UPDATE,this.matrixWorldNeedsUpdate=!1,this.layers=new Kr,this.visible=!0,this.castShadow=!1,this.receiveShadow=!1,this.frustumCulled=!0,this.renderOrder=0,this.animations=[],this.userData={}}onBeforeShadow(){}onAfterShadow(){}onBeforeRender(){}onAfterRender(){}applyMatrix4(t){this.matrixAutoUpdate&&this.updateMatrix(),this.matrix.premultiply(t),this.matrix.decompose(this.position,this.quaternion,this.scale)}applyQuaternion(t){return this.quaternion.premultiply(t),this}setRotationFromAxisAngle(t,e){this.quaternion.setFromAxisAngle(t,e)}setRotationFromEuler(t){this.quaternion.setFromEuler(t,!0)}setRotationFromMatrix(t){this.quaternion.setFromRotationMatrix(t)}setRotationFromQuaternion(t){this.quaternion.copy(t)}rotateOnAxis(t,e){return Ar.setFromAxisAngle(t,e),this.quaternion.multiply(Ar),this}rotateOnWorldAxis(t,e){return Ar.setFromAxisAngle(t,e),this.quaternion.premultiply(Ar),this}rotateX(t){return this.rotateOnAxis(hp,t)}rotateY(t){return this.rotateOnAxis(up,t)}rotateZ(t){return this.rotateOnAxis(dp,t)}translateOnAxis(t,e){return cp.copy(t).applyQuaternion(this.quaternion),this.position.add(cp.multiplyScalar(e)),this}translateX(t){return this.translateOnAxis(hp,t)}translateY(t){return this.translateOnAxis(up,t)}translateZ(t){return this.translateOnAxis(dp,t)}localToWorld(t){return this.updateWorldMatrix(!0,!1),t.applyMatrix4(this.matrixWorld)}worldToLocal(t){return this.updateWorldMatrix(!0,!1),t.applyMatrix4(Di.copy(this.matrixWorld).invert())}lookAt(t,e,n){t.isVector3?il.copy(t):il.set(t,e,n);let i=this.parent;this.updateWorldMatrix(!0,!1),Io.setFromMatrixPosition(this.matrixWorld),this.isCamera||this.isLight?Di.lookAt(Io,il,this.up):Di.lookAt(il,Io,this.up),this.quaternion.setFromRotationMatrix(Di),i&&(Di.extractRotation(i.matrixWorld),Ar.setFromRotationMatrix(Di),this.quaternion.premultiply(Ar.invert()))}add(t){if(arguments.length>1){for(let e=0;e<arguments.length;e++)this.add(arguments[e]);return this}return t===this?(console.error("THREE.Object3D.add: object can't be added as a child of itself.",t),this):(t&&t.isObject3D?(t.removeFromParent(),t.parent=this,this.children.push(t),t.dispatchEvent(fp),Rr.child=t,this.dispatchEvent(Rr),Rr.child=null):console.error("THREE.Object3D.add: object not an instance of THREE.Object3D.",t),this)}remove(t){if(arguments.length>1){for(let n=0;n<arguments.length;n++)this.remove(arguments[n]);return this}let e=this.children.indexOf(t);return e!==-1&&(t.parent=null,this.children.splice(e,1),t.dispatchEvent(tv),lu.child=t,this.dispatchEvent(lu),lu.child=null),this}removeFromParent(){let t=this.parent;return t!==null&&t.remove(this),this}clear(){return this.remove(...this.children)}attach(t){return this.updateWorldMatrix(!0,!1),Di.copy(this.matrixWorld).invert(),t.parent!==null&&(t.parent.updateWorldMatrix(!0,!1),Di.multiply(t.parent.matrixWorld)),t.applyMatrix4(Di),t.removeFromParent(),t.parent=this,this.children.push(t),t.updateWorldMatrix(!1,!0),t.dispatchEvent(fp),Rr.child=t,this.dispatchEvent(Rr),Rr.child=null,this}getObjectById(t){return this.getObjectByProperty("id",t)}getObjectByName(t){return this.getObjectByProperty("name",t)}getObjectByProperty(t,e){if(this[t]===e)return this;for(let n=0,i=this.children.length;n<i;n++){let o=this.children[n].getObjectByProperty(t,e);if(o!==void 0)return o}}getObjectsByProperty(t,e,n=[]){this[t]===e&&n.push(this);let i=this.children;for(let r=0,o=i.length;r<o;r++)i[r].getObjectsByProperty(t,e,n);return n}getWorldPosition(t){return this.updateWorldMatrix(!0,!1),t.setFromMatrixPosition(this.matrixWorld)}getWorldQuaternion(t){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(Io,t,Qx),t}getWorldScale(t){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(Io,$x,t),t}getWorldDirection(t){this.updateWorldMatrix(!0,!1);let e=this.matrixWorld.elements;return t.set(e[8],e[9],e[10]).normalize()}raycast(){}traverse(t){t(this);let e=this.children;for(let n=0,i=e.length;n<i;n++)e[n].traverse(t)}traverseVisible(t){if(this.visible===!1)return;t(this);let e=this.children;for(let n=0,i=e.length;n<i;n++)e[n].traverseVisible(t)}traverseAncestors(t){let e=this.parent;e!==null&&(t(e),e.traverseAncestors(t))}updateMatrix(){this.matrix.compose(this.position,this.quaternion,this.scale),this.matrixWorldNeedsUpdate=!0}updateMatrixWorld(t){this.matrixAutoUpdate&&this.updateMatrix(),(this.matrixWorldNeedsUpdate||t)&&(this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),this.matrixWorldNeedsUpdate=!1,t=!0);let e=this.children;for(let n=0,i=e.length;n<i;n++)e[n].updateMatrixWorld(t)}updateWorldMatrix(t,e){let n=this.parent;if(t===!0&&n!==null&&n.updateWorldMatrix(!0,!1),this.matrixAutoUpdate&&this.updateMatrix(),this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),e===!0){let i=this.children;for(let r=0,o=i.length;r<o;r++)i[r].updateWorldMatrix(!1,!0)}}toJSON(t){let e=t===void 0||typeof t=="string",n={};e&&(t={geometries:{},materials:{},textures:{},images:{},shapes:{},skeletons:{},animations:{},nodes:{}},n.metadata={version:4.6,type:"Object",generator:"Object3D.toJSON"});let i={};i.uuid=this.uuid,i.type=this.type,this.name!==""&&(i.name=this.name),this.castShadow===!0&&(i.castShadow=!0),this.receiveShadow===!0&&(i.receiveShadow=!0),this.visible===!1&&(i.visible=!1),this.frustumCulled===!1&&(i.frustumCulled=!1),this.renderOrder!==0&&(i.renderOrder=this.renderOrder),Object.keys(this.userData).length>0&&(i.userData=this.userData),i.layers=this.layers.mask,i.matrix=this.matrix.toArray(),i.up=this.up.toArray(),this.matrixAutoUpdate===!1&&(i.matrixAutoUpdate=!1),this.isInstancedMesh&&(i.type="InstancedMesh",i.count=this.count,i.instanceMatrix=this.instanceMatrix.toJSON(),this.instanceColor!==null&&(i.instanceColor=this.instanceColor.toJSON())),this.isBatchedMesh&&(i.type="BatchedMesh",i.perObjectFrustumCulled=this.perObjectFrustumCulled,i.sortObjects=this.sortObjects,i.drawRanges=this._drawRanges,i.reservedRanges=this._reservedRanges,i.visibility=this._visibility,i.active=this._active,i.bounds=this._bounds.map(a=>({boxInitialized:a.boxInitialized,boxMin:a.box.min.toArray(),boxMax:a.box.max.toArray(),sphereInitialized:a.sphereInitialized,sphereRadius:a.sphere.radius,sphereCenter:a.sphere.center.toArray()})),i.maxInstanceCount=this._maxInstanceCount,i.maxVertexCount=this._maxVertexCount,i.maxIndexCount=this._maxIndexCount,i.geometryInitialized=this._geometryInitialized,i.geometryCount=this._geometryCount,i.matricesTexture=this._matricesTexture.toJSON(t),this._colorsTexture!==null&&(i.colorsTexture=this._colorsTexture.toJSON(t)),this.boundingSphere!==null&&(i.boundingSphere={center:i.boundingSphere.center.toArray(),radius:i.boundingSphere.radius}),this.boundingBox!==null&&(i.boundingBox={min:i.boundingBox.min.toArray(),max:i.boundingBox.max.toArray()}));function r(a,l){return a[l.uuid]===void 0&&(a[l.uuid]=l.toJSON(t)),l.uuid}if(this.isScene)this.background&&(this.background.isColor?i.background=this.background.toJSON():this.background.isTexture&&(i.background=this.background.toJSON(t).uuid)),this.environment&&this.environment.isTexture&&this.environment.isRenderTargetTexture!==!0&&(i.environment=this.environment.toJSON(t).uuid);else if(this.isMesh||this.isLine||this.isPoints){i.geometry=r(t.geometries,this.geometry);let a=this.geometry.parameters;if(a!==void 0&&a.shapes!==void 0){let l=a.shapes;if(Array.isArray(l))for(let c=0,h=l.length;c<h;c++){let u=l[c];r(t.shapes,u)}else r(t.shapes,l)}}if(this.isSkinnedMesh&&(i.bindMode=this.bindMode,i.bindMatrix=this.bindMatrix.toArray(),this.skeleton!==void 0&&(r(t.skeletons,this.skeleton),i.skeleton=this.skeleton.uuid)),this.material!==void 0)if(Array.isArray(this.material)){let a=[];for(let l=0,c=this.material.length;l<c;l++)a.push(r(t.materials,this.material[l]));i.material=a}else i.material=r(t.materials,this.material);if(this.children.length>0){i.children=[];for(let a=0;a<this.children.length;a++)i.children.push(this.children[a].toJSON(t).object)}if(this.animations.length>0){i.animations=[];for(let a=0;a<this.animations.length;a++){let l=this.animations[a];i.animations.push(r(t.animations,l))}}if(e){let a=o(t.geometries),l=o(t.materials),c=o(t.textures),h=o(t.images),u=o(t.shapes),d=o(t.skeletons),f=o(t.animations),m=o(t.nodes);a.length>0&&(n.geometries=a),l.length>0&&(n.materials=l),c.length>0&&(n.textures=c),h.length>0&&(n.images=h),u.length>0&&(n.shapes=u),d.length>0&&(n.skeletons=d),f.length>0&&(n.animations=f),m.length>0&&(n.nodes=m)}return n.object=i,n;function o(a){let l=[];for(let c in a){let h=a[c];delete h.metadata,l.push(h)}return l}}clone(t){return new this.constructor().copy(this,t)}copy(t,e=!0){if(this.name=t.name,this.up.copy(t.up),this.position.copy(t.position),this.rotation.order=t.rotation.order,this.quaternion.copy(t.quaternion),this.scale.copy(t.scale),this.matrix.copy(t.matrix),this.matrixWorld.copy(t.matrixWorld),this.matrixAutoUpdate=t.matrixAutoUpdate,this.matrixWorldAutoUpdate=t.matrixWorldAutoUpdate,this.matrixWorldNeedsUpdate=t.matrixWorldNeedsUpdate,this.layers.mask=t.layers.mask,this.visible=t.visible,this.castShadow=t.castShadow,this.receiveShadow=t.receiveShadow,this.frustumCulled=t.frustumCulled,this.renderOrder=t.renderOrder,this.animations=t.animations.slice(),this.userData=JSON.parse(JSON.stringify(t.userData)),e===!0)for(let n=0;n<t.children.length;n++){let i=t.children[n];this.add(i.clone())}return this}};ye.DEFAULT_UP=new w(0,1,0);ye.DEFAULT_MATRIX_AUTO_UPDATE=!0;ye.DEFAULT_MATRIX_WORLD_AUTO_UPDATE=!0;var ni=new w,Li=new w,cu=new w,Ui=new w,Cr=new w,Pr=new w,pp=new w,hu=new w,uu=new w,du=new w,fu=new me,pu=new me,mu=new me,di=class s{constructor(t=new w,e=new w,n=new w){this.a=t,this.b=e,this.c=n}static getNormal(t,e,n,i){i.subVectors(n,e),ni.subVectors(t,e),i.cross(ni);let r=i.lengthSq();return r>0?i.multiplyScalar(1/Math.sqrt(r)):i.set(0,0,0)}static getBarycoord(t,e,n,i,r){ni.subVectors(i,e),Li.subVectors(n,e),cu.subVectors(t,e);let o=ni.dot(ni),a=ni.dot(Li),l=ni.dot(cu),c=Li.dot(Li),h=Li.dot(cu),u=o*c-a*a;if(u===0)return r.set(0,0,0),null;let d=1/u,f=(c*l-a*h)*d,m=(o*h-a*l)*d;return r.set(1-f-m,m,f)}static containsPoint(t,e,n,i){return this.getBarycoord(t,e,n,i,Ui)===null?!1:Ui.x>=0&&Ui.y>=0&&Ui.x+Ui.y<=1}static getInterpolation(t,e,n,i,r,o,a,l){return this.getBarycoord(t,e,n,i,Ui)===null?(l.x=0,l.y=0,"z"in l&&(l.z=0),"w"in l&&(l.w=0),null):(l.setScalar(0),l.addScaledVector(r,Ui.x),l.addScaledVector(o,Ui.y),l.addScaledVector(a,Ui.z),l)}static getInterpolatedAttribute(t,e,n,i,r,o){return fu.setScalar(0),pu.setScalar(0),mu.setScalar(0),fu.fromBufferAttribute(t,e),pu.fromBufferAttribute(t,n),mu.fromBufferAttribute(t,i),o.setScalar(0),o.addScaledVector(fu,r.x),o.addScaledVector(pu,r.y),o.addScaledVector(mu,r.z),o}static isFrontFacing(t,e,n,i){return ni.subVectors(n,e),Li.subVectors(t,e),ni.cross(Li).dot(i)<0}set(t,e,n){return this.a.copy(t),this.b.copy(e),this.c.copy(n),this}setFromPointsAndIndices(t,e,n,i){return this.a.copy(t[e]),this.b.copy(t[n]),this.c.copy(t[i]),this}setFromAttributeAndIndices(t,e,n,i){return this.a.fromBufferAttribute(t,e),this.b.fromBufferAttribute(t,n),this.c.fromBufferAttribute(t,i),this}clone(){return new this.constructor().copy(this)}copy(t){return this.a.copy(t.a),this.b.copy(t.b),this.c.copy(t.c),this}getArea(){return ni.subVectors(this.c,this.b),Li.subVectors(this.a,this.b),ni.cross(Li).length()*.5}getMidpoint(t){return t.addVectors(this.a,this.b).add(this.c).multiplyScalar(1/3)}getNormal(t){return s.getNormal(this.a,this.b,this.c,t)}getPlane(t){return t.setFromCoplanarPoints(this.a,this.b,this.c)}getBarycoord(t,e){return s.getBarycoord(t,this.a,this.b,this.c,e)}getInterpolation(t,e,n,i,r){return s.getInterpolation(t,this.a,this.b,this.c,e,n,i,r)}containsPoint(t){return s.containsPoint(t,this.a,this.b,this.c)}isFrontFacing(t){return s.isFrontFacing(this.a,this.b,this.c,t)}intersectsBox(t){return t.intersectsTriangle(this)}closestPointToPoint(t,e){let n=this.a,i=this.b,r=this.c,o,a;Cr.subVectors(i,n),Pr.subVectors(r,n),hu.subVectors(t,n);let l=Cr.dot(hu),c=Pr.dot(hu);if(l<=0&&c<=0)return e.copy(n);uu.subVectors(t,i);let h=Cr.dot(uu),u=Pr.dot(uu);if(h>=0&&u<=h)return e.copy(i);let d=l*u-h*c;if(d<=0&&l>=0&&h<=0)return o=l/(l-h),e.copy(n).addScaledVector(Cr,o);du.subVectors(t,r);let f=Cr.dot(du),m=Pr.dot(du);if(m>=0&&f<=m)return e.copy(r);let x=f*c-l*m;if(x<=0&&c>=0&&m<=0)return a=c/(c-m),e.copy(n).addScaledVector(Pr,a);let g=h*m-f*u;if(g<=0&&u-h>=0&&f-m>=0)return pp.subVectors(r,i),a=(u-h)/(u-h+(f-m)),e.copy(i).addScaledVector(pp,a);let p=1/(g+x+d);return o=x*p,a=d*p,e.copy(n).addScaledVector(Cr,o).addScaledVector(Pr,a)}equals(t){return t.a.equals(this.a)&&t.b.equals(this.b)&&t.c.equals(this.c)}},gm={aliceblue:15792383,antiquewhite:16444375,aqua:65535,aquamarine:8388564,azure:15794175,beige:16119260,bisque:16770244,black:0,blanchedalmond:16772045,blue:255,blueviolet:9055202,brown:10824234,burlywood:14596231,cadetblue:6266528,chartreuse:8388352,chocolate:13789470,coral:16744272,cornflowerblue:6591981,cornsilk:16775388,crimson:14423100,cyan:65535,darkblue:139,darkcyan:35723,darkgoldenrod:12092939,darkgray:11119017,darkgreen:25600,darkgrey:11119017,darkkhaki:12433259,darkmagenta:9109643,darkolivegreen:5597999,darkorange:16747520,darkorchid:10040012,darkred:9109504,darksalmon:15308410,darkseagreen:9419919,darkslateblue:4734347,darkslategray:3100495,darkslategrey:3100495,darkturquoise:52945,darkviolet:9699539,deeppink:16716947,deepskyblue:49151,dimgray:6908265,dimgrey:6908265,dodgerblue:2003199,firebrick:11674146,floralwhite:16775920,forestgreen:2263842,fuchsia:16711935,gainsboro:14474460,ghostwhite:16316671,gold:16766720,goldenrod:14329120,gray:8421504,green:32768,greenyellow:11403055,grey:8421504,honeydew:15794160,hotpink:16738740,indianred:13458524,indigo:4915330,ivory:16777200,khaki:15787660,lavender:15132410,lavenderblush:16773365,lawngreen:8190976,lemonchiffon:16775885,lightblue:11393254,lightcoral:15761536,lightcyan:14745599,lightgoldenrodyellow:16448210,lightgray:13882323,lightgreen:9498256,lightgrey:13882323,lightpink:16758465,lightsalmon:16752762,lightseagreen:2142890,lightskyblue:8900346,lightslategray:7833753,lightslategrey:7833753,lightsteelblue:11584734,lightyellow:16777184,lime:65280,limegreen:3329330,linen:16445670,magenta:16711935,maroon:8388608,mediumaquamarine:6737322,mediumblue:205,mediumorchid:12211667,mediumpurple:9662683,mediumseagreen:3978097,mediumslateblue:8087790,mediumspringgreen:64154,mediumturquoise:4772300,mediumvioletred:13047173,midnightblue:1644912,mintcream:16121850,mistyrose:16770273,moccasin:16770229,navajowhite:16768685,navy:128,oldlace:16643558,olive:8421376,olivedrab:7048739,orange:16753920,orangered:16729344,orchid:14315734,palegoldenrod:15657130,palegreen:10025880,paleturquoise:11529966,palevioletred:14381203,papayawhip:16773077,peachpuff:16767673,peru:13468991,pink:16761035,plum:14524637,powderblue:11591910,purple:8388736,rebeccapurple:6697881,red:16711680,rosybrown:12357519,royalblue:4286945,saddlebrown:9127187,salmon:16416882,sandybrown:16032864,seagreen:3050327,seashell:16774638,sienna:10506797,silver:12632256,skyblue:8900331,slateblue:6970061,slategray:7372944,slategrey:7372944,snow:16775930,springgreen:65407,steelblue:4620980,tan:13808780,teal:32896,thistle:14204888,tomato:16737095,turquoise:4251856,violet:15631086,wheat:16113331,white:16777215,whitesmoke:16119285,yellow:16776960,yellowgreen:10145074},ps={h:0,s:0,l:0},sl={h:0,s:0,l:0};function gu(s,t,e){return e<0&&(e+=1),e>1&&(e-=1),e<1/6?s+(t-s)*6*e:e<1/2?t:e<2/3?s+(t-s)*6*(2/3-e):s}var Mt=class{constructor(t,e,n){return this.isColor=!0,this.r=1,this.g=1,this.b=1,this.set(t,e,n)}set(t,e,n){if(e===void 0&&n===void 0){let i=t;i&&i.isColor?this.copy(i):typeof i=="number"?this.setHex(i):typeof i=="string"&&this.setStyle(i)}else this.setRGB(t,e,n);return this}setScalar(t){return this.r=t,this.g=t,this.b=t,this}setHex(t,e=ke){return t=Math.floor(t),this.r=(t>>16&255)/255,this.g=(t>>8&255)/255,this.b=(t&255)/255,fe.toWorkingColorSpace(this,e),this}setRGB(t,e,n,i=fe.workingColorSpace){return this.r=t,this.g=e,this.b=n,fe.toWorkingColorSpace(this,i),this}setHSL(t,e,n,i=fe.workingColorSpace){if(t=Sf(t,1),e=He(e,0,1),n=He(n,0,1),e===0)this.r=this.g=this.b=n;else{let r=n<=.5?n*(1+e):n+e-n*e,o=2*n-r;this.r=gu(o,r,t+1/3),this.g=gu(o,r,t),this.b=gu(o,r,t-1/3)}return fe.toWorkingColorSpace(this,i),this}setStyle(t,e=ke){function n(r){r!==void 0&&parseFloat(r)<1&&console.warn("THREE.Color: Alpha component of "+t+" will be ignored.")}let i;if(i=/^(\w+)\(([^\)]*)\)/.exec(t)){let r,o=i[1],a=i[2];switch(o){case"rgb":case"rgba":if(r=/^\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return n(r[4]),this.setRGB(Math.min(255,parseInt(r[1],10))/255,Math.min(255,parseInt(r[2],10))/255,Math.min(255,parseInt(r[3],10))/255,e);if(r=/^\s*(\d+)\%\s*,\s*(\d+)\%\s*,\s*(\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return n(r[4]),this.setRGB(Math.min(100,parseInt(r[1],10))/100,Math.min(100,parseInt(r[2],10))/100,Math.min(100,parseInt(r[3],10))/100,e);break;case"hsl":case"hsla":if(r=/^\s*(\d*\.?\d+)\s*,\s*(\d*\.?\d+)\%\s*,\s*(\d*\.?\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(a))return n(r[4]),this.setHSL(parseFloat(r[1])/360,parseFloat(r[2])/100,parseFloat(r[3])/100,e);break;default:console.warn("THREE.Color: Unknown color model "+t)}}else if(i=/^\#([A-Fa-f\d]+)$/.exec(t)){let r=i[1],o=r.length;if(o===3)return this.setRGB(parseInt(r.charAt(0),16)/15,parseInt(r.charAt(1),16)/15,parseInt(r.charAt(2),16)/15,e);if(o===6)return this.setHex(parseInt(r,16),e);console.warn("THREE.Color: Invalid hex color "+t)}else if(t&&t.length>0)return this.setColorName(t,e);return this}setColorName(t,e=ke){let n=gm[t.toLowerCase()];return n!==void 0?this.setHex(n,e):console.warn("THREE.Color: Unknown color "+t),this}clone(){return new this.constructor(this.r,this.g,this.b)}copy(t){return this.r=t.r,this.g=t.g,this.b=t.b,this}copySRGBToLinear(t){return this.r=Hi(t.r),this.g=Hi(t.g),this.b=Hi(t.b),this}copyLinearToSRGB(t){return this.r=Wr(t.r),this.g=Wr(t.g),this.b=Wr(t.b),this}convertSRGBToLinear(){return this.copySRGBToLinear(this),this}convertLinearToSRGB(){return this.copyLinearToSRGB(this),this}getHex(t=ke){return fe.fromWorkingColorSpace(mn.copy(this),t),Math.round(He(mn.r*255,0,255))*65536+Math.round(He(mn.g*255,0,255))*256+Math.round(He(mn.b*255,0,255))}getHexString(t=ke){return("000000"+this.getHex(t).toString(16)).slice(-6)}getHSL(t,e=fe.workingColorSpace){fe.fromWorkingColorSpace(mn.copy(this),e);let n=mn.r,i=mn.g,r=mn.b,o=Math.max(n,i,r),a=Math.min(n,i,r),l,c,h=(a+o)/2;if(a===o)l=0,c=0;else{let u=o-a;switch(c=h<=.5?u/(o+a):u/(2-o-a),o){case n:l=(i-r)/u+(i<r?6:0);break;case i:l=(r-n)/u+2;break;case r:l=(n-i)/u+4;break}l/=6}return t.h=l,t.s=c,t.l=h,t}getRGB(t,e=fe.workingColorSpace){return fe.fromWorkingColorSpace(mn.copy(this),e),t.r=mn.r,t.g=mn.g,t.b=mn.b,t}getStyle(t=ke){fe.fromWorkingColorSpace(mn.copy(this),t);let e=mn.r,n=mn.g,i=mn.b;return t!==ke?`color(${t} ${e.toFixed(3)} ${n.toFixed(3)} ${i.toFixed(3)})`:`rgb(${Math.round(e*255)},${Math.round(n*255)},${Math.round(i*255)})`}offsetHSL(t,e,n){return this.getHSL(ps),this.setHSL(ps.h+t,ps.s+e,ps.l+n)}add(t){return this.r+=t.r,this.g+=t.g,this.b+=t.b,this}addColors(t,e){return this.r=t.r+e.r,this.g=t.g+e.g,this.b=t.b+e.b,this}addScalar(t){return this.r+=t,this.g+=t,this.b+=t,this}sub(t){return this.r=Math.max(0,this.r-t.r),this.g=Math.max(0,this.g-t.g),this.b=Math.max(0,this.b-t.b),this}multiply(t){return this.r*=t.r,this.g*=t.g,this.b*=t.b,this}multiplyScalar(t){return this.r*=t,this.g*=t,this.b*=t,this}lerp(t,e){return this.r+=(t.r-this.r)*e,this.g+=(t.g-this.g)*e,this.b+=(t.b-this.b)*e,this}lerpColors(t,e,n){return this.r=t.r+(e.r-t.r)*n,this.g=t.g+(e.g-t.g)*n,this.b=t.b+(e.b-t.b)*n,this}lerpHSL(t,e){this.getHSL(ps),t.getHSL(sl);let n=Ko(ps.h,sl.h,e),i=Ko(ps.s,sl.s,e),r=Ko(ps.l,sl.l,e);return this.setHSL(n,i,r),this}setFromVector3(t){return this.r=t.x,this.g=t.y,this.b=t.z,this}applyMatrix3(t){let e=this.r,n=this.g,i=this.b,r=t.elements;return this.r=r[0]*e+r[3]*n+r[6]*i,this.g=r[1]*e+r[4]*n+r[7]*i,this.b=r[2]*e+r[5]*n+r[8]*i,this}equals(t){return t.r===this.r&&t.g===this.g&&t.b===this.b}fromArray(t,e=0){return this.r=t[e],this.g=t[e+1],this.b=t[e+2],this}toArray(t=[],e=0){return t[e]=this.r,t[e+1]=this.g,t[e+2]=this.b,t}fromBufferAttribute(t,e){return this.r=t.getX(e),this.g=t.getY(e),this.b=t.getZ(e),this}toJSON(){return this.getHex()}*[Symbol.iterator](){yield this.r,yield this.g,yield this.b}},mn=new Mt;Mt.NAMES=gm;var ev=0,ln=class extends Jn{static get type(){return"Material"}get type(){return this.constructor.type}set type(t){}constructor(){super(),this.isMaterial=!0,Object.defineProperty(this,"id",{value:ev++}),this.uuid=zn(),this.name="",this.blending=Ks,this.side=si,this.vertexColors=!1,this.opacity=1,this.transparent=!1,this.alphaHash=!1,this.blendSrc=Yr,this.blendDst=Gl,this.blendEquation=xn,this.blendSrcAlpha=null,this.blendDstAlpha=null,this.blendEquationAlpha=null,this.blendColor=new Mt(0,0,0),this.blendAlpha=0,this.depthFunc=$s,this.depthTest=!0,this.depthWrite=!0,this.stencilWriteMask=255,this.stencilFunc=Xu,this.stencilRef=0,this.stencilFuncMask=255,this.stencilFail=Ws,this.stencilZFail=Ws,this.stencilZPass=Ws,this.stencilWrite=!1,this.clippingPlanes=null,this.clipIntersection=!1,this.clipShadows=!1,this.shadowSide=null,this.colorWrite=!0,this.precision=null,this.polygonOffset=!1,this.polygonOffsetFactor=0,this.polygonOffsetUnits=0,this.dithering=!1,this.alphaToCoverage=!1,this.premultipliedAlpha=!1,this.forceSinglePass=!1,this.visible=!0,this.toneMapped=!0,this.userData={},this.version=0,this._alphaTest=0}get alphaTest(){return this._alphaTest}set alphaTest(t){this._alphaTest>0!=t>0&&this.version++,this._alphaTest=t}onBeforeRender(){}onBeforeCompile(){}customProgramCacheKey(){return this.onBeforeCompile.toString()}setValues(t){if(t!==void 0)for(let e in t){let n=t[e];if(n===void 0){console.warn(`THREE.Material: parameter '${e}' has value of undefined.`);continue}let i=this[e];if(i===void 0){console.warn(`THREE.Material: '${e}' is not a property of THREE.${this.type}.`);continue}i&&i.isColor?i.set(n):i&&i.isVector3&&n&&n.isVector3?i.copy(n):this[e]=n}}toJSON(t){let e=t===void 0||typeof t=="string";e&&(t={textures:{},images:{}});let n={metadata:{version:4.6,type:"Material",generator:"Material.toJSON"}};n.uuid=this.uuid,n.type=this.type,this.name!==""&&(n.name=this.name),this.color&&this.color.isColor&&(n.color=this.color.getHex()),this.roughness!==void 0&&(n.roughness=this.roughness),this.metalness!==void 0&&(n.metalness=this.metalness),this.sheen!==void 0&&(n.sheen=this.sheen),this.sheenColor&&this.sheenColor.isColor&&(n.sheenColor=this.sheenColor.getHex()),this.sheenRoughness!==void 0&&(n.sheenRoughness=this.sheenRoughness),this.emissive&&this.emissive.isColor&&(n.emissive=this.emissive.getHex()),this.emissiveIntensity!==void 0&&this.emissiveIntensity!==1&&(n.emissiveIntensity=this.emissiveIntensity),this.specular&&this.specular.isColor&&(n.specular=this.specular.getHex()),this.specularIntensity!==void 0&&(n.specularIntensity=this.specularIntensity),this.specularColor&&this.specularColor.isColor&&(n.specularColor=this.specularColor.getHex()),this.shininess!==void 0&&(n.shininess=this.shininess),this.clearcoat!==void 0&&(n.clearcoat=this.clearcoat),this.clearcoatRoughness!==void 0&&(n.clearcoatRoughness=this.clearcoatRoughness),this.clearcoatMap&&this.clearcoatMap.isTexture&&(n.clearcoatMap=this.clearcoatMap.toJSON(t).uuid),this.clearcoatRoughnessMap&&this.clearcoatRoughnessMap.isTexture&&(n.clearcoatRoughnessMap=this.clearcoatRoughnessMap.toJSON(t).uuid),this.clearcoatNormalMap&&this.clearcoatNormalMap.isTexture&&(n.clearcoatNormalMap=this.clearcoatNormalMap.toJSON(t).uuid,n.clearcoatNormalScale=this.clearcoatNormalScale.toArray()),this.dispersion!==void 0&&(n.dispersion=this.dispersion),this.iridescence!==void 0&&(n.iridescence=this.iridescence),this.iridescenceIOR!==void 0&&(n.iridescenceIOR=this.iridescenceIOR),this.iridescenceThicknessRange!==void 0&&(n.iridescenceThicknessRange=this.iridescenceThicknessRange),this.iridescenceMap&&this.iridescenceMap.isTexture&&(n.iridescenceMap=this.iridescenceMap.toJSON(t).uuid),this.iridescenceThicknessMap&&this.iridescenceThicknessMap.isTexture&&(n.iridescenceThicknessMap=this.iridescenceThicknessMap.toJSON(t).uuid),this.anisotropy!==void 0&&(n.anisotropy=this.anisotropy),this.anisotropyRotation!==void 0&&(n.anisotropyRotation=this.anisotropyRotation),this.anisotropyMap&&this.anisotropyMap.isTexture&&(n.anisotropyMap=this.anisotropyMap.toJSON(t).uuid),this.map&&this.map.isTexture&&(n.map=this.map.toJSON(t).uuid),this.matcap&&this.matcap.isTexture&&(n.matcap=this.matcap.toJSON(t).uuid),this.alphaMap&&this.alphaMap.isTexture&&(n.alphaMap=this.alphaMap.toJSON(t).uuid),this.lightMap&&this.lightMap.isTexture&&(n.lightMap=this.lightMap.toJSON(t).uuid,n.lightMapIntensity=this.lightMapIntensity),this.aoMap&&this.aoMap.isTexture&&(n.aoMap=this.aoMap.toJSON(t).uuid,n.aoMapIntensity=this.aoMapIntensity),this.bumpMap&&this.bumpMap.isTexture&&(n.bumpMap=this.bumpMap.toJSON(t).uuid,n.bumpScale=this.bumpScale),this.normalMap&&this.normalMap.isTexture&&(n.normalMap=this.normalMap.toJSON(t).uuid,n.normalMapType=this.normalMapType,n.normalScale=this.normalScale.toArray()),this.displacementMap&&this.displacementMap.isTexture&&(n.displacementMap=this.displacementMap.toJSON(t).uuid,n.displacementScale=this.displacementScale,n.displacementBias=this.displacementBias),this.roughnessMap&&this.roughnessMap.isTexture&&(n.roughnessMap=this.roughnessMap.toJSON(t).uuid),this.metalnessMap&&this.metalnessMap.isTexture&&(n.metalnessMap=this.metalnessMap.toJSON(t).uuid),this.emissiveMap&&this.emissiveMap.isTexture&&(n.emissiveMap=this.emissiveMap.toJSON(t).uuid),this.specularMap&&this.specularMap.isTexture&&(n.specularMap=this.specularMap.toJSON(t).uuid),this.specularIntensityMap&&this.specularIntensityMap.isTexture&&(n.specularIntensityMap=this.specularIntensityMap.toJSON(t).uuid),this.specularColorMap&&this.specularColorMap.isTexture&&(n.specularColorMap=this.specularColorMap.toJSON(t).uuid),this.envMap&&this.envMap.isTexture&&(n.envMap=this.envMap.toJSON(t).uuid,this.combine!==void 0&&(n.combine=this.combine)),this.envMapRotation!==void 0&&(n.envMapRotation=this.envMapRotation.toArray()),this.envMapIntensity!==void 0&&(n.envMapIntensity=this.envMapIntensity),this.reflectivity!==void 0&&(n.reflectivity=this.reflectivity),this.refractionRatio!==void 0&&(n.refractionRatio=this.refractionRatio),this.gradientMap&&this.gradientMap.isTexture&&(n.gradientMap=this.gradientMap.toJSON(t).uuid),this.transmission!==void 0&&(n.transmission=this.transmission),this.transmissionMap&&this.transmissionMap.isTexture&&(n.transmissionMap=this.transmissionMap.toJSON(t).uuid),this.thickness!==void 0&&(n.thickness=this.thickness),this.thicknessMap&&this.thicknessMap.isTexture&&(n.thicknessMap=this.thicknessMap.toJSON(t).uuid),this.attenuationDistance!==void 0&&this.attenuationDistance!==1/0&&(n.attenuationDistance=this.attenuationDistance),this.attenuationColor!==void 0&&(n.attenuationColor=this.attenuationColor.getHex()),this.size!==void 0&&(n.size=this.size),this.shadowSide!==null&&(n.shadowSide=this.shadowSide),this.sizeAttenuation!==void 0&&(n.sizeAttenuation=this.sizeAttenuation),this.blending!==Ks&&(n.blending=this.blending),this.side!==si&&(n.side=this.side),this.vertexColors===!0&&(n.vertexColors=!0),this.opacity<1&&(n.opacity=this.opacity),this.transparent===!0&&(n.transparent=!0),this.blendSrc!==Yr&&(n.blendSrc=this.blendSrc),this.blendDst!==Gl&&(n.blendDst=this.blendDst),this.blendEquation!==xn&&(n.blendEquation=this.blendEquation),this.blendSrcAlpha!==null&&(n.blendSrcAlpha=this.blendSrcAlpha),this.blendDstAlpha!==null&&(n.blendDstAlpha=this.blendDstAlpha),this.blendEquationAlpha!==null&&(n.blendEquationAlpha=this.blendEquationAlpha),this.blendColor&&this.blendColor.isColor&&(n.blendColor=this.blendColor.getHex()),this.blendAlpha!==0&&(n.blendAlpha=this.blendAlpha),this.depthFunc!==$s&&(n.depthFunc=this.depthFunc),this.depthTest===!1&&(n.depthTest=this.depthTest),this.depthWrite===!1&&(n.depthWrite=this.depthWrite),this.colorWrite===!1&&(n.colorWrite=this.colorWrite),this.stencilWriteMask!==255&&(n.stencilWriteMask=this.stencilWriteMask),this.stencilFunc!==Xu&&(n.stencilFunc=this.stencilFunc),this.stencilRef!==0&&(n.stencilRef=this.stencilRef),this.stencilFuncMask!==255&&(n.stencilFuncMask=this.stencilFuncMask),this.stencilFail!==Ws&&(n.stencilFail=this.stencilFail),this.stencilZFail!==Ws&&(n.stencilZFail=this.stencilZFail),this.stencilZPass!==Ws&&(n.stencilZPass=this.stencilZPass),this.stencilWrite===!0&&(n.stencilWrite=this.stencilWrite),this.rotation!==void 0&&this.rotation!==0&&(n.rotation=this.rotation),this.polygonOffset===!0&&(n.polygonOffset=!0),this.polygonOffsetFactor!==0&&(n.polygonOffsetFactor=this.polygonOffsetFactor),this.polygonOffsetUnits!==0&&(n.polygonOffsetUnits=this.polygonOffsetUnits),this.linewidth!==void 0&&this.linewidth!==1&&(n.linewidth=this.linewidth),this.dashSize!==void 0&&(n.dashSize=this.dashSize),this.gapSize!==void 0&&(n.gapSize=this.gapSize),this.scale!==void 0&&(n.scale=this.scale),this.dithering===!0&&(n.dithering=!0),this.alphaTest>0&&(n.alphaTest=this.alphaTest),this.alphaHash===!0&&(n.alphaHash=!0),this.alphaToCoverage===!0&&(n.alphaToCoverage=!0),this.premultipliedAlpha===!0&&(n.premultipliedAlpha=!0),this.forceSinglePass===!0&&(n.forceSinglePass=!0),this.wireframe===!0&&(n.wireframe=!0),this.wireframeLinewidth>1&&(n.wireframeLinewidth=this.wireframeLinewidth),this.wireframeLinecap!=="round"&&(n.wireframeLinecap=this.wireframeLinecap),this.wireframeLinejoin!=="round"&&(n.wireframeLinejoin=this.wireframeLinejoin),this.flatShading===!0&&(n.flatShading=!0),this.visible===!1&&(n.visible=!1),this.toneMapped===!1&&(n.toneMapped=!1),this.fog===!1&&(n.fog=!1),Object.keys(this.userData).length>0&&(n.userData=this.userData);function i(r){let o=[];for(let a in r){let l=r[a];delete l.metadata,o.push(l)}return o}if(e){let r=i(t.textures),o=i(t.images);r.length>0&&(n.textures=r),o.length>0&&(n.images=o)}return n}clone(){return new this.constructor().copy(this)}copy(t){this.name=t.name,this.blending=t.blending,this.side=t.side,this.vertexColors=t.vertexColors,this.opacity=t.opacity,this.transparent=t.transparent,this.blendSrc=t.blendSrc,this.blendDst=t.blendDst,this.blendEquation=t.blendEquation,this.blendSrcAlpha=t.blendSrcAlpha,this.blendDstAlpha=t.blendDstAlpha,this.blendEquationAlpha=t.blendEquationAlpha,this.blendColor.copy(t.blendColor),this.blendAlpha=t.blendAlpha,this.depthFunc=t.depthFunc,this.depthTest=t.depthTest,this.depthWrite=t.depthWrite,this.stencilWriteMask=t.stencilWriteMask,this.stencilFunc=t.stencilFunc,this.stencilRef=t.stencilRef,this.stencilFuncMask=t.stencilFuncMask,this.stencilFail=t.stencilFail,this.stencilZFail=t.stencilZFail,this.stencilZPass=t.stencilZPass,this.stencilWrite=t.stencilWrite;let e=t.clippingPlanes,n=null;if(e!==null){let i=e.length;n=new Array(i);for(let r=0;r!==i;++r)n[r]=e[r].clone()}return this.clippingPlanes=n,this.clipIntersection=t.clipIntersection,this.clipShadows=t.clipShadows,this.shadowSide=t.shadowSide,this.colorWrite=t.colorWrite,this.precision=t.precision,this.polygonOffset=t.polygonOffset,this.polygonOffsetFactor=t.polygonOffsetFactor,this.polygonOffsetUnits=t.polygonOffsetUnits,this.dithering=t.dithering,this.alphaTest=t.alphaTest,this.alphaHash=t.alphaHash,this.alphaToCoverage=t.alphaToCoverage,this.premultipliedAlpha=t.premultipliedAlpha,this.forceSinglePass=t.forceSinglePass,this.visible=t.visible,this.toneMapped=t.toneMapped,this.userData=JSON.parse(JSON.stringify(t.userData)),this}dispose(){this.dispatchEvent({type:"dispose"})}set needsUpdate(t){t===!0&&this.version++}onBuild(){console.warn("Material: onBuild() has been removed.")}},de=class extends ln{static get type(){return"MeshBasicMaterial"}constructor(t){super(),this.isMeshBasicMaterial=!0,this.color=new Mt(16777215),this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.specularMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new kn,this.combine=Fa,this.reflectivity=1,this.refractionRatio=.98,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.lightMap=t.lightMap,this.lightMapIntensity=t.lightMapIntensity,this.aoMap=t.aoMap,this.aoMapIntensity=t.aoMapIntensity,this.specularMap=t.specularMap,this.alphaMap=t.alphaMap,this.envMap=t.envMap,this.envMapRotation.copy(t.envMapRotation),this.combine=t.combine,this.reflectivity=t.reflectivity,this.refractionRatio=t.refractionRatio,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.wireframeLinecap=t.wireframeLinecap,this.wireframeLinejoin=t.wireframeLinejoin,this.fog=t.fog,this}},Fi=nv();function nv(){let s=new ArrayBuffer(4),t=new Float32Array(s),e=new Uint32Array(s),n=new Uint32Array(512),i=new Uint32Array(512);for(let l=0;l<256;++l){let c=l-127;c<-27?(n[l]=0,n[l|256]=32768,i[l]=24,i[l|256]=24):c<-14?(n[l]=1024>>-c-14,n[l|256]=1024>>-c-14|32768,i[l]=-c-1,i[l|256]=-c-1):c<=15?(n[l]=c+15<<10,n[l|256]=c+15<<10|32768,i[l]=13,i[l|256]=13):c<128?(n[l]=31744,n[l|256]=64512,i[l]=24,i[l|256]=24):(n[l]=31744,n[l|256]=64512,i[l]=13,i[l|256]=13)}let r=new Uint32Array(2048),o=new Uint32Array(64),a=new Uint32Array(64);for(let l=1;l<1024;++l){let c=l<<13,h=0;for(;(c&8388608)===0;)c<<=1,h-=8388608;c&=-8388609,h+=947912704,r[l]=c|h}for(let l=1024;l<2048;++l)r[l]=939524096+(l-1024<<13);for(let l=1;l<31;++l)o[l]=l<<23;o[31]=1199570944,o[32]=2147483648;for(let l=33;l<63;++l)o[l]=2147483648+(l-32<<23);o[63]=3347054592;for(let l=1;l<64;++l)l!==32&&(a[l]=1024);return{floatView:t,uint32View:e,baseTable:n,shiftTable:i,mantissaTable:r,exponentTable:o,offsetTable:a}}function Pn(s){Math.abs(s)>65504&&console.warn("THREE.DataUtils.toHalfFloat(): Value out of range."),s=He(s,-65504,65504),Fi.floatView[0]=s;let t=Fi.uint32View[0],e=t>>23&511;return Fi.baseTable[e]+((t&8388607)>>Fi.shiftTable[e])}function Vo(s){let t=s>>10;return Fi.uint32View[0]=Fi.mantissaTable[Fi.offsetTable[t]+(s&1023)]+Fi.exponentTable[t],Fi.floatView[0]}var iv={toHalfFloat:Pn,fromHalfFloat:Vo},Je=new w,rl=new nt,pe=class{constructor(t,e,n=!1){if(Array.isArray(t))throw new TypeError("THREE.BufferAttribute: array should be a Typed Array.");this.isBufferAttribute=!0,this.name="",this.array=t,this.itemSize=e,this.count=t!==void 0?t.length/e:0,this.normalized=n,this.usage=oa,this.updateRanges=[],this.gpuType=In,this.version=0}onUploadCallback(){}set needsUpdate(t){t===!0&&this.version++}setUsage(t){return this.usage=t,this}addUpdateRange(t,e){this.updateRanges.push({start:t,count:e})}clearUpdateRanges(){this.updateRanges.length=0}copy(t){return this.name=t.name,this.array=new t.array.constructor(t.array),this.itemSize=t.itemSize,this.count=t.count,this.normalized=t.normalized,this.usage=t.usage,this.gpuType=t.gpuType,this}copyAt(t,e,n){t*=this.itemSize,n*=e.itemSize;for(let i=0,r=this.itemSize;i<r;i++)this.array[t+i]=e.array[n+i];return this}copyArray(t){return this.array.set(t),this}applyMatrix3(t){if(this.itemSize===2)for(let e=0,n=this.count;e<n;e++)rl.fromBufferAttribute(this,e),rl.applyMatrix3(t),this.setXY(e,rl.x,rl.y);else if(this.itemSize===3)for(let e=0,n=this.count;e<n;e++)Je.fromBufferAttribute(this,e),Je.applyMatrix3(t),this.setXYZ(e,Je.x,Je.y,Je.z);return this}applyMatrix4(t){for(let e=0,n=this.count;e<n;e++)Je.fromBufferAttribute(this,e),Je.applyMatrix4(t),this.setXYZ(e,Je.x,Je.y,Je.z);return this}applyNormalMatrix(t){for(let e=0,n=this.count;e<n;e++)Je.fromBufferAttribute(this,e),Je.applyNormalMatrix(t),this.setXYZ(e,Je.x,Je.y,Je.z);return this}transformDirection(t){for(let e=0,n=this.count;e<n;e++)Je.fromBufferAttribute(this,e),Je.transformDirection(t),this.setXYZ(e,Je.x,Je.y,Je.z);return this}set(t,e=0){return this.array.set(t,e),this}getComponent(t,e){let n=this.array[t*this.itemSize+e];return this.normalized&&(n=bn(n,this.array)),n}setComponent(t,e,n){return this.normalized&&(n=re(n,this.array)),this.array[t*this.itemSize+e]=n,this}getX(t){let e=this.array[t*this.itemSize];return this.normalized&&(e=bn(e,this.array)),e}setX(t,e){return this.normalized&&(e=re(e,this.array)),this.array[t*this.itemSize]=e,this}getY(t){let e=this.array[t*this.itemSize+1];return this.normalized&&(e=bn(e,this.array)),e}setY(t,e){return this.normalized&&(e=re(e,this.array)),this.array[t*this.itemSize+1]=e,this}getZ(t){let e=this.array[t*this.itemSize+2];return this.normalized&&(e=bn(e,this.array)),e}setZ(t,e){return this.normalized&&(e=re(e,this.array)),this.array[t*this.itemSize+2]=e,this}getW(t){let e=this.array[t*this.itemSize+3];return this.normalized&&(e=bn(e,this.array)),e}setW(t,e){return this.normalized&&(e=re(e,this.array)),this.array[t*this.itemSize+3]=e,this}setXY(t,e,n){return t*=this.itemSize,this.normalized&&(e=re(e,this.array),n=re(n,this.array)),this.array[t+0]=e,this.array[t+1]=n,this}setXYZ(t,e,n,i){return t*=this.itemSize,this.normalized&&(e=re(e,this.array),n=re(n,this.array),i=re(i,this.array)),this.array[t+0]=e,this.array[t+1]=n,this.array[t+2]=i,this}setXYZW(t,e,n,i,r){return t*=this.itemSize,this.normalized&&(e=re(e,this.array),n=re(n,this.array),i=re(i,this.array),r=re(r,this.array)),this.array[t+0]=e,this.array[t+1]=n,this.array[t+2]=i,this.array[t+3]=r,this}onUpload(t){return this.onUploadCallback=t,this}clone(){return new this.constructor(this.array,this.itemSize).copy(this)}toJSON(){let t={itemSize:this.itemSize,type:this.array.constructor.name,array:Array.from(this.array),normalized:this.normalized};return this.name!==""&&(t.name=this.name),this.usage!==oa&&(t.usage=this.usage),t}},Ju=class extends pe{constructor(t,e,n){super(new Int8Array(t),e,n)}},Ku=class extends pe{constructor(t,e,n){super(new Uint8Array(t),e,n)}},ju=class extends pe{constructor(t,e,n){super(new Uint8ClampedArray(t),e,n)}},Qu=class extends pe{constructor(t,e,n){super(new Int16Array(t),e,n)}},ha=class extends pe{constructor(t,e,n){super(new Uint16Array(t),e,n)}},$u=class extends pe{constructor(t,e,n){super(new Int32Array(t),e,n)}},ua=class extends pe{constructor(t,e,n){super(new Uint32Array(t),e,n)}},td=class extends pe{constructor(t,e,n){super(new Uint16Array(t),e,n),this.isFloat16BufferAttribute=!0}getX(t){let e=Vo(this.array[t*this.itemSize]);return this.normalized&&(e=bn(e,this.array)),e}setX(t,e){return this.normalized&&(e=re(e,this.array)),this.array[t*this.itemSize]=Pn(e),this}getY(t){let e=Vo(this.array[t*this.itemSize+1]);return this.normalized&&(e=bn(e,this.array)),e}setY(t,e){return this.normalized&&(e=re(e,this.array)),this.array[t*this.itemSize+1]=Pn(e),this}getZ(t){let e=Vo(this.array[t*this.itemSize+2]);return this.normalized&&(e=bn(e,this.array)),e}setZ(t,e){return this.normalized&&(e=re(e,this.array)),this.array[t*this.itemSize+2]=Pn(e),this}getW(t){let e=Vo(this.array[t*this.itemSize+3]);return this.normalized&&(e=bn(e,this.array)),e}setW(t,e){return this.normalized&&(e=re(e,this.array)),this.array[t*this.itemSize+3]=Pn(e),this}setXY(t,e,n){return t*=this.itemSize,this.normalized&&(e=re(e,this.array),n=re(n,this.array)),this.array[t+0]=Pn(e),this.array[t+1]=Pn(n),this}setXYZ(t,e,n,i){return t*=this.itemSize,this.normalized&&(e=re(e,this.array),n=re(n,this.array),i=re(i,this.array)),this.array[t+0]=Pn(e),this.array[t+1]=Pn(n),this.array[t+2]=Pn(i),this}setXYZW(t,e,n,i,r){return t*=this.itemSize,this.normalized&&(e=re(e,this.array),n=re(n,this.array),i=re(i,this.array),r=re(r,this.array)),this.array[t+0]=Pn(e),this.array[t+1]=Pn(n),this.array[t+2]=Pn(i),this.array[t+3]=Pn(r),this}},kt=class extends pe{constructor(t,e,n){super(new Float32Array(t),e,n)}},sv=0,Xn=new Xt,xu=new ye,Ir=new w,Bn=new un,Do=new un,on=new w,$t=class s extends Jn{constructor(){super(),this.isBufferGeometry=!0,Object.defineProperty(this,"id",{value:sv++}),this.uuid=zn(),this.name="",this.type="BufferGeometry",this.index=null,this.indirect=null,this.attributes={},this.morphAttributes={},this.morphTargetsRelative=!1,this.groups=[],this.boundingBox=null,this.boundingSphere=null,this.drawRange={start:0,count:1/0},this.userData={}}getIndex(){return this.index}setIndex(t){return Array.isArray(t)?this.index=new(pm(t)?ua:ha)(t,1):this.index=t,this}setIndirect(t){return this.indirect=t,this}getIndirect(){return this.indirect}getAttribute(t){return this.attributes[t]}setAttribute(t,e){return this.attributes[t]=e,this}deleteAttribute(t){return delete this.attributes[t],this}hasAttribute(t){return this.attributes[t]!==void 0}addGroup(t,e,n=0){this.groups.push({start:t,count:e,materialIndex:n})}clearGroups(){this.groups=[]}setDrawRange(t,e){this.drawRange.start=t,this.drawRange.count=e}applyMatrix4(t){let e=this.attributes.position;e!==void 0&&(e.applyMatrix4(t),e.needsUpdate=!0);let n=this.attributes.normal;if(n!==void 0){let r=new se().getNormalMatrix(t);n.applyNormalMatrix(r),n.needsUpdate=!0}let i=this.attributes.tangent;return i!==void 0&&(i.transformDirection(t),i.needsUpdate=!0),this.boundingBox!==null&&this.computeBoundingBox(),this.boundingSphere!==null&&this.computeBoundingSphere(),this}applyQuaternion(t){return Xn.makeRotationFromQuaternion(t),this.applyMatrix4(Xn),this}rotateX(t){return Xn.makeRotationX(t),this.applyMatrix4(Xn),this}rotateY(t){return Xn.makeRotationY(t),this.applyMatrix4(Xn),this}rotateZ(t){return Xn.makeRotationZ(t),this.applyMatrix4(Xn),this}translate(t,e,n){return Xn.makeTranslation(t,e,n),this.applyMatrix4(Xn),this}scale(t,e,n){return Xn.makeScale(t,e,n),this.applyMatrix4(Xn),this}lookAt(t){return xu.lookAt(t),xu.updateMatrix(),this.applyMatrix4(xu.matrix),this}center(){return this.computeBoundingBox(),this.boundingBox.getCenter(Ir).negate(),this.translate(Ir.x,Ir.y,Ir.z),this}setFromPoints(t){let e=this.getAttribute("position");if(e===void 0){let n=[];for(let i=0,r=t.length;i<r;i++){let o=t[i];n.push(o.x,o.y,o.z||0)}this.setAttribute("position",new kt(n,3))}else{for(let n=0,i=e.count;n<i;n++){let r=t[n];e.setXYZ(n,r.x,r.y,r.z||0)}t.length>e.count&&console.warn("THREE.BufferGeometry: Buffer size too small for points data. Use .dispose() and create a new geometry."),e.needsUpdate=!0}return this}computeBoundingBox(){this.boundingBox===null&&(this.boundingBox=new un);let t=this.attributes.position,e=this.morphAttributes.position;if(t&&t.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingBox(): GLBufferAttribute requires a manual bounding box.",this),this.boundingBox.set(new w(-1/0,-1/0,-1/0),new w(1/0,1/0,1/0));return}if(t!==void 0){if(this.boundingBox.setFromBufferAttribute(t),e)for(let n=0,i=e.length;n<i;n++){let r=e[n];Bn.setFromBufferAttribute(r),this.morphTargetsRelative?(on.addVectors(this.boundingBox.min,Bn.min),this.boundingBox.expandByPoint(on),on.addVectors(this.boundingBox.max,Bn.max),this.boundingBox.expandByPoint(on)):(this.boundingBox.expandByPoint(Bn.min),this.boundingBox.expandByPoint(Bn.max))}}else this.boundingBox.makeEmpty();(isNaN(this.boundingBox.min.x)||isNaN(this.boundingBox.min.y)||isNaN(this.boundingBox.min.z))&&console.error('THREE.BufferGeometry.computeBoundingBox(): Computed min/max have NaN values. The "position" attribute is likely to have NaN values.',this)}computeBoundingSphere(){this.boundingSphere===null&&(this.boundingSphere=new an);let t=this.attributes.position,e=this.morphAttributes.position;if(t&&t.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingSphere(): GLBufferAttribute requires a manual bounding sphere.",this),this.boundingSphere.set(new w,1/0);return}if(t){let n=this.boundingSphere.center;if(Bn.setFromBufferAttribute(t),e)for(let r=0,o=e.length;r<o;r++){let a=e[r];Do.setFromBufferAttribute(a),this.morphTargetsRelative?(on.addVectors(Bn.min,Do.min),Bn.expandByPoint(on),on.addVectors(Bn.max,Do.max),Bn.expandByPoint(on)):(Bn.expandByPoint(Do.min),Bn.expandByPoint(Do.max))}Bn.getCenter(n);let i=0;for(let r=0,o=t.count;r<o;r++)on.fromBufferAttribute(t,r),i=Math.max(i,n.distanceToSquared(on));if(e)for(let r=0,o=e.length;r<o;r++){let a=e[r],l=this.morphTargetsRelative;for(let c=0,h=a.count;c<h;c++)on.fromBufferAttribute(a,c),l&&(Ir.fromBufferAttribute(t,c),on.add(Ir)),i=Math.max(i,n.distanceToSquared(on))}this.boundingSphere.radius=Math.sqrt(i),isNaN(this.boundingSphere.radius)&&console.error('THREE.BufferGeometry.computeBoundingSphere(): Computed radius is NaN. The "position" attribute is likely to have NaN values.',this)}}computeTangents(){let t=this.index,e=this.attributes;if(t===null||e.position===void 0||e.normal===void 0||e.uv===void 0){console.error("THREE.BufferGeometry: .computeTangents() failed. Missing required attributes (index, position, normal or uv)");return}let n=e.position,i=e.normal,r=e.uv;this.hasAttribute("tangent")===!1&&this.setAttribute("tangent",new pe(new Float32Array(4*n.count),4));let o=this.getAttribute("tangent"),a=[],l=[];for(let C=0;C<n.count;C++)a[C]=new w,l[C]=new w;let c=new w,h=new w,u=new w,d=new nt,f=new nt,m=new nt,x=new w,g=new w;function p(C,S,M){c.fromBufferAttribute(n,C),h.fromBufferAttribute(n,S),u.fromBufferAttribute(n,M),d.fromBufferAttribute(r,C),f.fromBufferAttribute(r,S),m.fromBufferAttribute(r,M),h.sub(c),u.sub(c),f.sub(d),m.sub(d);let D=1/(f.x*m.y-m.x*f.y);isFinite(D)&&(x.copy(h).multiplyScalar(m.y).addScaledVector(u,-f.y).multiplyScalar(D),g.copy(u).multiplyScalar(f.x).addScaledVector(h,-m.x).multiplyScalar(D),a[C].add(x),a[S].add(x),a[M].add(x),l[C].add(g),l[S].add(g),l[M].add(g))}let y=this.groups;y.length===0&&(y=[{start:0,count:t.count}]);for(let C=0,S=y.length;C<S;++C){let M=y[C],D=M.start,V=M.count;for(let F=D,K=D+V;F<K;F+=3)p(t.getX(F+0),t.getX(F+1),t.getX(F+2))}let _=new w,v=new w,R=new w,E=new w;function A(C){R.fromBufferAttribute(i,C),E.copy(R);let S=a[C];_.copy(S),_.sub(R.multiplyScalar(R.dot(S))).normalize(),v.crossVectors(E,S);let D=v.dot(l[C])<0?-1:1;o.setXYZW(C,_.x,_.y,_.z,D)}for(let C=0,S=y.length;C<S;++C){let M=y[C],D=M.start,V=M.count;for(let F=D,K=D+V;F<K;F+=3)A(t.getX(F+0)),A(t.getX(F+1)),A(t.getX(F+2))}}computeVertexNormals(){let t=this.index,e=this.getAttribute("position");if(e!==void 0){let n=this.getAttribute("normal");if(n===void 0)n=new pe(new Float32Array(e.count*3),3),this.setAttribute("normal",n);else for(let d=0,f=n.count;d<f;d++)n.setXYZ(d,0,0,0);let i=new w,r=new w,o=new w,a=new w,l=new w,c=new w,h=new w,u=new w;if(t)for(let d=0,f=t.count;d<f;d+=3){let m=t.getX(d+0),x=t.getX(d+1),g=t.getX(d+2);i.fromBufferAttribute(e,m),r.fromBufferAttribute(e,x),o.fromBufferAttribute(e,g),h.subVectors(o,r),u.subVectors(i,r),h.cross(u),a.fromBufferAttribute(n,m),l.fromBufferAttribute(n,x),c.fromBufferAttribute(n,g),a.add(h),l.add(h),c.add(h),n.setXYZ(m,a.x,a.y,a.z),n.setXYZ(x,l.x,l.y,l.z),n.setXYZ(g,c.x,c.y,c.z)}else for(let d=0,f=e.count;d<f;d+=3)i.fromBufferAttribute(e,d+0),r.fromBufferAttribute(e,d+1),o.fromBufferAttribute(e,d+2),h.subVectors(o,r),u.subVectors(i,r),h.cross(u),n.setXYZ(d+0,h.x,h.y,h.z),n.setXYZ(d+1,h.x,h.y,h.z),n.setXYZ(d+2,h.x,h.y,h.z);this.normalizeNormals(),n.needsUpdate=!0}}normalizeNormals(){let t=this.attributes.normal;for(let e=0,n=t.count;e<n;e++)on.fromBufferAttribute(t,e),on.normalize(),t.setXYZ(e,on.x,on.y,on.z)}toNonIndexed(){function t(a,l){let c=a.array,h=a.itemSize,u=a.normalized,d=new c.constructor(l.length*h),f=0,m=0;for(let x=0,g=l.length;x<g;x++){a.isInterleavedBufferAttribute?f=l[x]*a.data.stride+a.offset:f=l[x]*h;for(let p=0;p<h;p++)d[m++]=c[f++]}return new pe(d,h,u)}if(this.index===null)return console.warn("THREE.BufferGeometry.toNonIndexed(): BufferGeometry is already non-indexed."),this;let e=new s,n=this.index.array,i=this.attributes;for(let a in i){let l=i[a],c=t(l,n);e.setAttribute(a,c)}let r=this.morphAttributes;for(let a in r){let l=[],c=r[a];for(let h=0,u=c.length;h<u;h++){let d=c[h],f=t(d,n);l.push(f)}e.morphAttributes[a]=l}e.morphTargetsRelative=this.morphTargetsRelative;let o=this.groups;for(let a=0,l=o.length;a<l;a++){let c=o[a];e.addGroup(c.start,c.count,c.materialIndex)}return e}toJSON(){let t={metadata:{version:4.6,type:"BufferGeometry",generator:"BufferGeometry.toJSON"}};if(t.uuid=this.uuid,t.type=this.type,this.name!==""&&(t.name=this.name),Object.keys(this.userData).length>0&&(t.userData=this.userData),this.parameters!==void 0){let l=this.parameters;for(let c in l)l[c]!==void 0&&(t[c]=l[c]);return t}t.data={attributes:{}};let e=this.index;e!==null&&(t.data.index={type:e.array.constructor.name,array:Array.prototype.slice.call(e.array)});let n=this.attributes;for(let l in n){let c=n[l];t.data.attributes[l]=c.toJSON(t.data)}let i={},r=!1;for(let l in this.morphAttributes){let c=this.morphAttributes[l],h=[];for(let u=0,d=c.length;u<d;u++){let f=c[u];h.push(f.toJSON(t.data))}h.length>0&&(i[l]=h,r=!0)}r&&(t.data.morphAttributes=i,t.data.morphTargetsRelative=this.morphTargetsRelative);let o=this.groups;o.length>0&&(t.data.groups=JSON.parse(JSON.stringify(o)));let a=this.boundingSphere;return a!==null&&(t.data.boundingSphere={center:a.center.toArray(),radius:a.radius}),t}clone(){return new this.constructor().copy(this)}copy(t){this.index=null,this.attributes={},this.morphAttributes={},this.groups=[],this.boundingBox=null,this.boundingSphere=null;let e={};this.name=t.name;let n=t.index;n!==null&&this.setIndex(n.clone(e));let i=t.attributes;for(let c in i){let h=i[c];this.setAttribute(c,h.clone(e))}let r=t.morphAttributes;for(let c in r){let h=[],u=r[c];for(let d=0,f=u.length;d<f;d++)h.push(u[d].clone(e));this.morphAttributes[c]=h}this.morphTargetsRelative=t.morphTargetsRelative;let o=t.groups;for(let c=0,h=o.length;c<h;c++){let u=o[c];this.addGroup(u.start,u.count,u.materialIndex)}let a=t.boundingBox;a!==null&&(this.boundingBox=a.clone());let l=t.boundingSphere;return l!==null&&(this.boundingSphere=l.clone()),this.drawRange.start=t.drawRange.start,this.drawRange.count=t.drawRange.count,this.userData=t.userData,this}dispose(){this.dispatchEvent({type:"dispose"})}},mp=new Xt,Ls=new gi,ol=new an,gp=new w,al=new w,ll=new w,cl=new w,vu=new w,hl=new w,xp=new w,ul=new w,zt=class extends ye{constructor(t=new $t,e=new de){super(),this.isMesh=!0,this.type="Mesh",this.geometry=t,this.material=e,this.updateMorphTargets()}copy(t,e){return super.copy(t,e),t.morphTargetInfluences!==void 0&&(this.morphTargetInfluences=t.morphTargetInfluences.slice()),t.morphTargetDictionary!==void 0&&(this.morphTargetDictionary=Object.assign({},t.morphTargetDictionary)),this.material=Array.isArray(t.material)?t.material.slice():t.material,this.geometry=t.geometry,this}updateMorphTargets(){let e=this.geometry.morphAttributes,n=Object.keys(e);if(n.length>0){let i=e[n[0]];if(i!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let r=0,o=i.length;r<o;r++){let a=i[r].name||String(r);this.morphTargetInfluences.push(0),this.morphTargetDictionary[a]=r}}}}getVertexPosition(t,e){let n=this.geometry,i=n.attributes.position,r=n.morphAttributes.position,o=n.morphTargetsRelative;e.fromBufferAttribute(i,t);let a=this.morphTargetInfluences;if(r&&a){hl.set(0,0,0);for(let l=0,c=r.length;l<c;l++){let h=a[l],u=r[l];h!==0&&(vu.fromBufferAttribute(u,t),o?hl.addScaledVector(vu,h):hl.addScaledVector(vu.sub(e),h))}e.add(hl)}return e}raycast(t,e){let n=this.geometry,i=this.material,r=this.matrixWorld;i!==void 0&&(n.boundingSphere===null&&n.computeBoundingSphere(),ol.copy(n.boundingSphere),ol.applyMatrix4(r),Ls.copy(t.ray).recast(t.near),!(ol.containsPoint(Ls.origin)===!1&&(Ls.intersectSphere(ol,gp)===null||Ls.origin.distanceToSquared(gp)>(t.far-t.near)**2))&&(mp.copy(r).invert(),Ls.copy(t.ray).applyMatrix4(mp),!(n.boundingBox!==null&&Ls.intersectsBox(n.boundingBox)===!1)&&this._computeIntersections(t,e,Ls)))}_computeIntersections(t,e,n){let i,r=this.geometry,o=this.material,a=r.index,l=r.attributes.position,c=r.attributes.uv,h=r.attributes.uv1,u=r.attributes.normal,d=r.groups,f=r.drawRange;if(a!==null)if(Array.isArray(o))for(let m=0,x=d.length;m<x;m++){let g=d[m],p=o[g.materialIndex],y=Math.max(g.start,f.start),_=Math.min(a.count,Math.min(g.start+g.count,f.start+f.count));for(let v=y,R=_;v<R;v+=3){let E=a.getX(v),A=a.getX(v+1),C=a.getX(v+2);i=dl(this,p,t,n,c,h,u,E,A,C),i&&(i.faceIndex=Math.floor(v/3),i.face.materialIndex=g.materialIndex,e.push(i))}}else{let m=Math.max(0,f.start),x=Math.min(a.count,f.start+f.count);for(let g=m,p=x;g<p;g+=3){let y=a.getX(g),_=a.getX(g+1),v=a.getX(g+2);i=dl(this,o,t,n,c,h,u,y,_,v),i&&(i.faceIndex=Math.floor(g/3),e.push(i))}}else if(l!==void 0)if(Array.isArray(o))for(let m=0,x=d.length;m<x;m++){let g=d[m],p=o[g.materialIndex],y=Math.max(g.start,f.start),_=Math.min(l.count,Math.min(g.start+g.count,f.start+f.count));for(let v=y,R=_;v<R;v+=3){let E=v,A=v+1,C=v+2;i=dl(this,p,t,n,c,h,u,E,A,C),i&&(i.faceIndex=Math.floor(v/3),i.face.materialIndex=g.materialIndex,e.push(i))}}else{let m=Math.max(0,f.start),x=Math.min(l.count,f.start+f.count);for(let g=m,p=x;g<p;g+=3){let y=g,_=g+1,v=g+2;i=dl(this,o,t,n,c,h,u,y,_,v),i&&(i.faceIndex=Math.floor(g/3),e.push(i))}}}};function rv(s,t,e,n,i,r,o,a){let l;if(t.side===hn?l=n.intersectTriangle(o,r,i,!0,a):l=n.intersectTriangle(i,r,o,t.side===si,a),l===null)return null;ul.copy(a),ul.applyMatrix4(s.matrixWorld);let c=e.ray.origin.distanceTo(ul);return c<e.near||c>e.far?null:{distance:c,point:ul.clone(),object:s}}function dl(s,t,e,n,i,r,o,a,l,c){s.getVertexPosition(a,al),s.getVertexPosition(l,ll),s.getVertexPosition(c,cl);let h=rv(s,t,e,n,al,ll,cl,xp);if(h){let u=new w;di.getBarycoord(xp,al,ll,cl,u),i&&(h.uv=di.getInterpolatedAttribute(i,a,l,c,u,new nt)),r&&(h.uv1=di.getInterpolatedAttribute(r,a,l,c,u,new nt)),o&&(h.normal=di.getInterpolatedAttribute(o,a,l,c,u,new w),h.normal.dot(n.direction)>0&&h.normal.multiplyScalar(-1));let d={a,b:l,c,normal:new w,materialIndex:0};di.getNormal(al,ll,cl,d.normal),h.face=d,h.barycoord=u}return h}var Pe=class s extends $t{constructor(t=1,e=1,n=1,i=1,r=1,o=1){super(),this.type="BoxGeometry",this.parameters={width:t,height:e,depth:n,widthSegments:i,heightSegments:r,depthSegments:o};let a=this;i=Math.floor(i),r=Math.floor(r),o=Math.floor(o);let l=[],c=[],h=[],u=[],d=0,f=0;m("z","y","x",-1,-1,n,e,t,o,r,0),m("z","y","x",1,-1,n,e,-t,o,r,1),m("x","z","y",1,1,t,n,e,i,o,2),m("x","z","y",1,-1,t,n,-e,i,o,3),m("x","y","z",1,-1,t,e,n,i,r,4),m("x","y","z",-1,-1,t,e,-n,i,r,5),this.setIndex(l),this.setAttribute("position",new kt(c,3)),this.setAttribute("normal",new kt(h,3)),this.setAttribute("uv",new kt(u,2));function m(x,g,p,y,_,v,R,E,A,C,S){let M=v/A,D=R/C,V=v/2,F=R/2,K=E/2,$=A+1,U=C+1,B=0,L=0,J=new w;for(let st=0;st<U;st++){let j=st*D-F;for(let dt=0;dt<$;dt++){let _t=dt*M-V;J[x]=_t*y,J[g]=j*_,J[p]=K,c.push(J.x,J.y,J.z),J[x]=0,J[g]=0,J[p]=E>0?1:-1,h.push(J.x,J.y,J.z),u.push(dt/A),u.push(1-st/C),B+=1}}for(let st=0;st<C;st++)for(let j=0;j<A;j++){let dt=d+j+$*st,_t=d+j+$*(st+1),q=d+(j+1)+$*(st+1),at=d+(j+1)+$*st;l.push(dt,_t,at),l.push(_t,q,at),L+=6}a.addGroup(f,L,S),f+=L,d+=B}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new s(t.width,t.height,t.depth,t.widthSegments,t.heightSegments,t.depthSegments)}};function jr(s){let t={};for(let e in s){t[e]={};for(let n in s[e]){let i=s[e][n];i&&(i.isColor||i.isMatrix3||i.isMatrix4||i.isVector2||i.isVector3||i.isVector4||i.isTexture||i.isQuaternion)?i.isRenderTargetTexture?(console.warn("UniformsUtils: Textures of render targets cannot be cloned via cloneUniforms() or mergeUniforms()."),t[e][n]=null):t[e][n]=i.clone():Array.isArray(i)?t[e][n]=i.slice():t[e][n]=i}}return t}function Mn(s){let t={};for(let e=0;e<s.length;e++){let n=jr(s[e]);for(let i in n)t[i]=n[i]}return t}function ov(s){let t=[];for(let e=0;e<s.length;e++)t.push(s[e].clone());return t}function xm(s){let t=s.getRenderTarget();return t===null?s.outputColorSpace:t.isXRRenderTarget===!0?t.texture.colorSpace:fe.workingColorSpace}var En={clone:jr,merge:Mn},av=`void main() {
	gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`,lv=`void main() {
	gl_FragColor = vec4( 1.0, 0.0, 0.0, 1.0 );
}`,Te=class extends ln{static get type(){return"ShaderMaterial"}constructor(t){super(),this.isShaderMaterial=!0,this.defines={},this.uniforms={},this.uniformsGroups=[],this.vertexShader=av,this.fragmentShader=lv,this.linewidth=1,this.wireframe=!1,this.wireframeLinewidth=1,this.fog=!1,this.lights=!1,this.clipping=!1,this.forceSinglePass=!0,this.extensions={clipCullDistance:!1,multiDraw:!1},this.defaultAttributeValues={color:[1,1,1],uv:[0,0],uv1:[0,0]},this.index0AttributeName=void 0,this.uniformsNeedUpdate=!1,this.glslVersion=null,t!==void 0&&this.setValues(t)}copy(t){return super.copy(t),this.fragmentShader=t.fragmentShader,this.vertexShader=t.vertexShader,this.uniforms=jr(t.uniforms),this.uniformsGroups=ov(t.uniformsGroups),this.defines=Object.assign({},t.defines),this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.fog=t.fog,this.lights=t.lights,this.clipping=t.clipping,this.extensions=Object.assign({},t.extensions),this.glslVersion=t.glslVersion,this}toJSON(t){let e=super.toJSON(t);e.glslVersion=this.glslVersion,e.uniforms={};for(let i in this.uniforms){let o=this.uniforms[i].value;o&&o.isTexture?e.uniforms[i]={type:"t",value:o.toJSON(t).uuid}:o&&o.isColor?e.uniforms[i]={type:"c",value:o.getHex()}:o&&o.isVector2?e.uniforms[i]={type:"v2",value:o.toArray()}:o&&o.isVector3?e.uniforms[i]={type:"v3",value:o.toArray()}:o&&o.isVector4?e.uniforms[i]={type:"v4",value:o.toArray()}:o&&o.isMatrix3?e.uniforms[i]={type:"m3",value:o.toArray()}:o&&o.isMatrix4?e.uniforms[i]={type:"m4",value:o.toArray()}:e.uniforms[i]={value:o}}Object.keys(this.defines).length>0&&(e.defines=this.defines),e.vertexShader=this.vertexShader,e.fragmentShader=this.fragmentShader,e.lights=this.lights,e.clipping=this.clipping;let n={};for(let i in this.extensions)this.extensions[i]===!0&&(n[i]=!0);return Object.keys(n).length>0&&(e.extensions=n),e}},Qr=class extends ye{constructor(){super(),this.isCamera=!0,this.type="Camera",this.matrixWorldInverse=new Xt,this.projectionMatrix=new Xt,this.projectionMatrixInverse=new Xt,this.coordinateSystem=pi}copy(t,e){return super.copy(t,e),this.matrixWorldInverse.copy(t.matrixWorldInverse),this.projectionMatrix.copy(t.projectionMatrix),this.projectionMatrixInverse.copy(t.projectionMatrixInverse),this.coordinateSystem=t.coordinateSystem,this}getWorldDirection(t){return super.getWorldDirection(t).negate()}updateMatrixWorld(t){super.updateMatrixWorld(t),this.matrixWorldInverse.copy(this.matrixWorld).invert()}updateWorldMatrix(t,e){super.updateWorldMatrix(t,e),this.matrixWorldInverse.copy(this.matrixWorld).invert()}clone(){return new this.constructor().copy(this)}},ms=new w,vp=new nt,_p=new nt,We=class extends Qr{constructor(t=50,e=1,n=.1,i=2e3){super(),this.isPerspectiveCamera=!0,this.type="PerspectiveCamera",this.fov=t,this.zoom=1,this.near=n,this.far=i,this.focus=10,this.aspect=e,this.view=null,this.filmGauge=35,this.filmOffset=0,this.updateProjectionMatrix()}copy(t,e){return super.copy(t,e),this.fov=t.fov,this.zoom=t.zoom,this.near=t.near,this.far=t.far,this.focus=t.focus,this.aspect=t.aspect,this.view=t.view===null?null:Object.assign({},t.view),this.filmGauge=t.filmGauge,this.filmOffset=t.filmOffset,this}setFocalLength(t){let e=.5*this.getFilmHeight()/t;this.fov=Zr*2*Math.atan(e),this.updateProjectionMatrix()}getFocalLength(){let t=Math.tan(Qs*.5*this.fov);return .5*this.getFilmHeight()/t}getEffectiveFOV(){return Zr*2*Math.atan(Math.tan(Qs*.5*this.fov)/this.zoom)}getFilmWidth(){return this.filmGauge*Math.min(this.aspect,1)}getFilmHeight(){return this.filmGauge/Math.max(this.aspect,1)}getViewBounds(t,e,n){ms.set(-1,-1,.5).applyMatrix4(this.projectionMatrixInverse),e.set(ms.x,ms.y).multiplyScalar(-t/ms.z),ms.set(1,1,.5).applyMatrix4(this.projectionMatrixInverse),n.set(ms.x,ms.y).multiplyScalar(-t/ms.z)}getViewSize(t,e){return this.getViewBounds(t,vp,_p),e.subVectors(_p,vp)}setViewOffset(t,e,n,i,r,o){this.aspect=t/e,this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=t,this.view.fullHeight=e,this.view.offsetX=n,this.view.offsetY=i,this.view.width=r,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){let t=this.near,e=t*Math.tan(Qs*.5*this.fov)/this.zoom,n=2*e,i=this.aspect*n,r=-.5*i,o=this.view;if(this.view!==null&&this.view.enabled){let l=o.fullWidth,c=o.fullHeight;r+=o.offsetX*i/l,e-=o.offsetY*n/c,i*=o.width/l,n*=o.height/c}let a=this.filmOffset;a!==0&&(r+=t*a/this.getFilmWidth()),this.projectionMatrix.makePerspective(r,r+i,e,e-n,t,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(t){let e=super.toJSON(t);return e.object.fov=this.fov,e.object.zoom=this.zoom,e.object.near=this.near,e.object.far=this.far,e.object.focus=this.focus,e.object.aspect=this.aspect,this.view!==null&&(e.object.view=Object.assign({},this.view)),e.object.filmGauge=this.filmGauge,e.object.filmOffset=this.filmOffset,e}},Dr=-90,Lr=1,wc=class extends ye{constructor(t,e,n){super(),this.type="CubeCamera",this.renderTarget=n,this.coordinateSystem=null,this.activeMipmapLevel=0;let i=new We(Dr,Lr,t,e);i.layers=this.layers,this.add(i);let r=new We(Dr,Lr,t,e);r.layers=this.layers,this.add(r);let o=new We(Dr,Lr,t,e);o.layers=this.layers,this.add(o);let a=new We(Dr,Lr,t,e);a.layers=this.layers,this.add(a);let l=new We(Dr,Lr,t,e);l.layers=this.layers,this.add(l);let c=new We(Dr,Lr,t,e);c.layers=this.layers,this.add(c)}updateCoordinateSystem(){let t=this.coordinateSystem,e=this.children.concat(),[n,i,r,o,a,l]=e;for(let c of e)this.remove(c);if(t===pi)n.up.set(0,1,0),n.lookAt(1,0,0),i.up.set(0,1,0),i.lookAt(-1,0,0),r.up.set(0,0,-1),r.lookAt(0,1,0),o.up.set(0,0,1),o.lookAt(0,-1,0),a.up.set(0,1,0),a.lookAt(0,0,1),l.up.set(0,1,0),l.lookAt(0,0,-1);else if(t===aa)n.up.set(0,-1,0),n.lookAt(-1,0,0),i.up.set(0,-1,0),i.lookAt(1,0,0),r.up.set(0,0,1),r.lookAt(0,1,0),o.up.set(0,0,-1),o.lookAt(0,-1,0),a.up.set(0,-1,0),a.lookAt(0,0,1),l.up.set(0,-1,0),l.lookAt(0,0,-1);else throw new Error("THREE.CubeCamera.updateCoordinateSystem(): Invalid coordinate system: "+t);for(let c of e)this.add(c),c.updateMatrixWorld()}update(t,e){this.parent===null&&this.updateMatrixWorld();let{renderTarget:n,activeMipmapLevel:i}=this;this.coordinateSystem!==t.coordinateSystem&&(this.coordinateSystem=t.coordinateSystem,this.updateCoordinateSystem());let[r,o,a,l,c,h]=this.children,u=t.getRenderTarget(),d=t.getActiveCubeFace(),f=t.getActiveMipmapLevel(),m=t.xr.enabled;t.xr.enabled=!1;let x=n.texture.generateMipmaps;n.texture.generateMipmaps=!1,t.setRenderTarget(n,0,i),t.render(e,r),t.setRenderTarget(n,1,i),t.render(e,o),t.setRenderTarget(n,2,i),t.render(e,a),t.setRenderTarget(n,3,i),t.render(e,l),t.setRenderTarget(n,4,i),t.render(e,c),n.texture.generateMipmaps=x,t.setRenderTarget(n,5,i),t.render(e,h),t.setRenderTarget(u,d,f),t.xr.enabled=m,n.texture.needsPMREMUpdate=!0}},tr=class extends $e{constructor(t,e,n,i,r,o,a,l,c,h){t=t!==void 0?t:[],e=e!==void 0?e:Vi,super(t,e,n,i,r,o,a,l,c,h),this.isCubeTexture=!0,this.flipY=!1}get images(){return this.image}set images(t){this.image=t}},Ac=class extends Ue{constructor(t=1,e={}){super(t,t,e),this.isWebGLCubeRenderTarget=!0;let n={width:t,height:t,depth:1},i=[n,n,n,n,n,n];this.texture=new tr(i,e.mapping,e.wrapS,e.wrapT,e.magFilter,e.minFilter,e.format,e.type,e.anisotropy,e.colorSpace),this.texture.isRenderTargetTexture=!0,this.texture.generateMipmaps=e.generateMipmaps!==void 0?e.generateMipmaps:!1,this.texture.minFilter=e.minFilter!==void 0?e.minFilter:Ve}fromEquirectangularTexture(t,e){this.texture.type=e.type,this.texture.colorSpace=e.colorSpace,this.texture.generateMipmaps=e.generateMipmaps,this.texture.minFilter=e.minFilter,this.texture.magFilter=e.magFilter;let n={uniforms:{tEquirect:{value:null}},vertexShader:`

				varying vec3 vWorldDirection;

				vec3 transformDirection( in vec3 dir, in mat4 matrix ) {

					return normalize( ( matrix * vec4( dir, 0.0 ) ).xyz );

				}

				void main() {

					vWorldDirection = transformDirection( position, modelMatrix );

					#include <begin_vertex>
					#include <project_vertex>

				}
			`,fragmentShader:`

				uniform sampler2D tEquirect;

				varying vec3 vWorldDirection;

				#include <common>

				void main() {

					vec3 direction = normalize( vWorldDirection );

					vec2 sampleUV = equirectUv( direction );

					gl_FragColor = texture2D( tEquirect, sampleUV );

				}
			`},i=new Pe(5,5,5),r=new Te({name:"CubemapFromEquirect",uniforms:jr(n.uniforms),vertexShader:n.vertexShader,fragmentShader:n.fragmentShader,side:hn,blending:Ke});r.uniforms.tEquirect.value=e;let o=new zt(i,r),a=e.minFilter;return e.minFilter===fi&&(e.minFilter=Ve),new wc(1,10,this).update(t,o),e.minFilter=a,o.geometry.dispose(),o.material.dispose(),this}clear(t,e,n,i){let r=t.getRenderTarget();for(let o=0;o<6;o++)t.setRenderTarget(this,o),t.clear(e,n,i);t.setRenderTarget(r)}},_u=new w,cv=new w,hv=new se,Yn=class{constructor(t=new w(1,0,0),e=0){this.isPlane=!0,this.normal=t,this.constant=e}set(t,e){return this.normal.copy(t),this.constant=e,this}setComponents(t,e,n,i){return this.normal.set(t,e,n),this.constant=i,this}setFromNormalAndCoplanarPoint(t,e){return this.normal.copy(t),this.constant=-e.dot(this.normal),this}setFromCoplanarPoints(t,e,n){let i=_u.subVectors(n,e).cross(cv.subVectors(t,e)).normalize();return this.setFromNormalAndCoplanarPoint(i,t),this}copy(t){return this.normal.copy(t.normal),this.constant=t.constant,this}normalize(){let t=1/this.normal.length();return this.normal.multiplyScalar(t),this.constant*=t,this}negate(){return this.constant*=-1,this.normal.negate(),this}distanceToPoint(t){return this.normal.dot(t)+this.constant}distanceToSphere(t){return this.distanceToPoint(t.center)-t.radius}projectPoint(t,e){return e.copy(t).addScaledVector(this.normal,-this.distanceToPoint(t))}intersectLine(t,e){let n=t.delta(_u),i=this.normal.dot(n);if(i===0)return this.distanceToPoint(t.start)===0?e.copy(t.start):null;let r=-(t.start.dot(this.normal)+this.constant)/i;return r<0||r>1?null:e.copy(t.start).addScaledVector(n,r)}intersectsLine(t){let e=this.distanceToPoint(t.start),n=this.distanceToPoint(t.end);return e<0&&n>0||n<0&&e>0}intersectsBox(t){return t.intersectsPlane(this)}intersectsSphere(t){return t.intersectsPlane(this)}coplanarPoint(t){return t.copy(this.normal).multiplyScalar(-this.constant)}applyMatrix4(t,e){let n=e||hv.getNormalMatrix(t),i=this.coplanarPoint(_u).applyMatrix4(t),r=this.normal.applyMatrix3(n).normalize();return this.constant=-i.dot(r),this}translate(t){return this.constant-=t.dot(this.normal),this}equals(t){return t.normal.equals(this.normal)&&t.constant===this.constant}clone(){return new this.constructor().copy(this)}},Us=new an,fl=new w,er=class{constructor(t=new Yn,e=new Yn,n=new Yn,i=new Yn,r=new Yn,o=new Yn){this.planes=[t,e,n,i,r,o]}set(t,e,n,i,r,o){let a=this.planes;return a[0].copy(t),a[1].copy(e),a[2].copy(n),a[3].copy(i),a[4].copy(r),a[5].copy(o),this}copy(t){let e=this.planes;for(let n=0;n<6;n++)e[n].copy(t.planes[n]);return this}setFromProjectionMatrix(t,e=pi){let n=this.planes,i=t.elements,r=i[0],o=i[1],a=i[2],l=i[3],c=i[4],h=i[5],u=i[6],d=i[7],f=i[8],m=i[9],x=i[10],g=i[11],p=i[12],y=i[13],_=i[14],v=i[15];if(n[0].setComponents(l-r,d-c,g-f,v-p).normalize(),n[1].setComponents(l+r,d+c,g+f,v+p).normalize(),n[2].setComponents(l+o,d+h,g+m,v+y).normalize(),n[3].setComponents(l-o,d-h,g-m,v-y).normalize(),n[4].setComponents(l-a,d-u,g-x,v-_).normalize(),e===pi)n[5].setComponents(l+a,d+u,g+x,v+_).normalize();else if(e===aa)n[5].setComponents(a,u,x,_).normalize();else throw new Error("THREE.Frustum.setFromProjectionMatrix(): Invalid coordinate system: "+e);return this}intersectsObject(t){if(t.boundingSphere!==void 0)t.boundingSphere===null&&t.computeBoundingSphere(),Us.copy(t.boundingSphere).applyMatrix4(t.matrixWorld);else{let e=t.geometry;e.boundingSphere===null&&e.computeBoundingSphere(),Us.copy(e.boundingSphere).applyMatrix4(t.matrixWorld)}return this.intersectsSphere(Us)}intersectsSprite(t){return Us.center.set(0,0,0),Us.radius=.7071067811865476,Us.applyMatrix4(t.matrixWorld),this.intersectsSphere(Us)}intersectsSphere(t){let e=this.planes,n=t.center,i=-t.radius;for(let r=0;r<6;r++)if(e[r].distanceToPoint(n)<i)return!1;return!0}intersectsBox(t){let e=this.planes;for(let n=0;n<6;n++){let i=e[n];if(fl.x=i.normal.x>0?t.max.x:t.min.x,fl.y=i.normal.y>0?t.max.y:t.min.y,fl.z=i.normal.z>0?t.max.z:t.min.z,i.distanceToPoint(fl)<0)return!1}return!0}containsPoint(t){let e=this.planes;for(let n=0;n<6;n++)if(e[n].distanceToPoint(t)<0)return!1;return!0}clone(){return new this.constructor().copy(this)}};function vm(){let s=null,t=!1,e=null,n=null;function i(r,o){e(r,o),n=s.requestAnimationFrame(i)}return{start:function(){t!==!0&&e!==null&&(n=s.requestAnimationFrame(i),t=!0)},stop:function(){s.cancelAnimationFrame(n),t=!1},setAnimationLoop:function(r){e=r},setContext:function(r){s=r}}}function uv(s){let t=new WeakMap;function e(a,l){let c=a.array,h=a.usage,u=c.byteLength,d=s.createBuffer();s.bindBuffer(l,d),s.bufferData(l,c,h),a.onUploadCallback();let f;if(c instanceof Float32Array)f=s.FLOAT;else if(c instanceof Uint16Array)a.isFloat16BufferAttribute?f=s.HALF_FLOAT:f=s.UNSIGNED_SHORT;else if(c instanceof Int16Array)f=s.SHORT;else if(c instanceof Uint32Array)f=s.UNSIGNED_INT;else if(c instanceof Int32Array)f=s.INT;else if(c instanceof Int8Array)f=s.BYTE;else if(c instanceof Uint8Array)f=s.UNSIGNED_BYTE;else if(c instanceof Uint8ClampedArray)f=s.UNSIGNED_BYTE;else throw new Error("THREE.WebGLAttributes: Unsupported buffer data format: "+c);return{buffer:d,type:f,bytesPerElement:c.BYTES_PER_ELEMENT,version:a.version,size:u}}function n(a,l,c){let h=l.array,u=l.updateRanges;if(s.bindBuffer(c,a),u.length===0)s.bufferSubData(c,0,h);else{u.sort((f,m)=>f.start-m.start);let d=0;for(let f=1;f<u.length;f++){let m=u[d],x=u[f];x.start<=m.start+m.count+1?m.count=Math.max(m.count,x.start+x.count-m.start):(++d,u[d]=x)}u.length=d+1;for(let f=0,m=u.length;f<m;f++){let x=u[f];s.bufferSubData(c,x.start*h.BYTES_PER_ELEMENT,h,x.start,x.count)}l.clearUpdateRanges()}l.onUploadCallback()}function i(a){return a.isInterleavedBufferAttribute&&(a=a.data),t.get(a)}function r(a){a.isInterleavedBufferAttribute&&(a=a.data);let l=t.get(a);l&&(s.deleteBuffer(l.buffer),t.delete(a))}function o(a,l){if(a.isInterleavedBufferAttribute&&(a=a.data),a.isGLBufferAttribute){let h=t.get(a);(!h||h.version<a.version)&&t.set(a,{buffer:a.buffer,type:a.type,bytesPerElement:a.elementSize,version:a.version});return}let c=t.get(a);if(c===void 0)t.set(a,e(a,l));else if(c.version<a.version){if(c.size!==a.array.byteLength)throw new Error("THREE.WebGLAttributes: The size of the buffer attribute's array buffer does not match the original size. Resizing buffer attributes is not supported.");n(c.buffer,a,l),c.version=a.version}}return{get:i,remove:r,update:o}}var Xe=class s extends $t{constructor(t=1,e=1,n=1,i=1){super(),this.type="PlaneGeometry",this.parameters={width:t,height:e,widthSegments:n,heightSegments:i};let r=t/2,o=e/2,a=Math.floor(n),l=Math.floor(i),c=a+1,h=l+1,u=t/a,d=e/l,f=[],m=[],x=[],g=[];for(let p=0;p<h;p++){let y=p*d-o;for(let _=0;_<c;_++){let v=_*u-r;m.push(v,-y,0),x.push(0,0,1),g.push(_/a),g.push(1-p/l)}}for(let p=0;p<l;p++)for(let y=0;y<a;y++){let _=y+c*p,v=y+c*(p+1),R=y+1+c*(p+1),E=y+1+c*p;f.push(_,v,E),f.push(v,R,E)}this.setIndex(f),this.setAttribute("position",new kt(m,3)),this.setAttribute("normal",new kt(x,3)),this.setAttribute("uv",new kt(g,2))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new s(t.width,t.height,t.widthSegments,t.heightSegments)}},dv=`#ifdef USE_ALPHAHASH
	if ( diffuseColor.a < getAlphaHashThreshold( vPosition ) ) discard;
#endif`,fv=`#ifdef USE_ALPHAHASH
	const float ALPHA_HASH_SCALE = 0.05;
	float hash2D( vec2 value ) {
		return fract( 1.0e4 * sin( 17.0 * value.x + 0.1 * value.y ) * ( 0.1 + abs( sin( 13.0 * value.y + value.x ) ) ) );
	}
	float hash3D( vec3 value ) {
		return hash2D( vec2( hash2D( value.xy ), value.z ) );
	}
	float getAlphaHashThreshold( vec3 position ) {
		float maxDeriv = max(
			length( dFdx( position.xyz ) ),
			length( dFdy( position.xyz ) )
		);
		float pixScale = 1.0 / ( ALPHA_HASH_SCALE * maxDeriv );
		vec2 pixScales = vec2(
			exp2( floor( log2( pixScale ) ) ),
			exp2( ceil( log2( pixScale ) ) )
		);
		vec2 alpha = vec2(
			hash3D( floor( pixScales.x * position.xyz ) ),
			hash3D( floor( pixScales.y * position.xyz ) )
		);
		float lerpFactor = fract( log2( pixScale ) );
		float x = ( 1.0 - lerpFactor ) * alpha.x + lerpFactor * alpha.y;
		float a = min( lerpFactor, 1.0 - lerpFactor );
		vec3 cases = vec3(
			x * x / ( 2.0 * a * ( 1.0 - a ) ),
			( x - 0.5 * a ) / ( 1.0 - a ),
			1.0 - ( ( 1.0 - x ) * ( 1.0 - x ) / ( 2.0 * a * ( 1.0 - a ) ) )
		);
		float threshold = ( x < ( 1.0 - a ) )
			? ( ( x < a ) ? cases.x : cases.y )
			: cases.z;
		return clamp( threshold , 1.0e-6, 1.0 );
	}
#endif`,pv=`#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, vAlphaMapUv ).g;
#endif`,mv=`#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif`,gv=`#ifdef USE_ALPHATEST
	#ifdef ALPHA_TO_COVERAGE
	diffuseColor.a = smoothstep( alphaTest, alphaTest + fwidth( diffuseColor.a ), diffuseColor.a );
	if ( diffuseColor.a == 0.0 ) discard;
	#else
	if ( diffuseColor.a < alphaTest ) discard;
	#endif
#endif`,xv=`#ifdef USE_ALPHATEST
	uniform float alphaTest;
#endif`,vv=`#ifdef USE_AOMAP
	float ambientOcclusion = ( texture2D( aoMap, vAoMapUv ).r - 1.0 ) * aoMapIntensity + 1.0;
	reflectedLight.indirectDiffuse *= ambientOcclusion;
	#if defined( USE_CLEARCOAT ) 
		clearcoatSpecularIndirect *= ambientOcclusion;
	#endif
	#if defined( USE_SHEEN ) 
		sheenSpecularIndirect *= ambientOcclusion;
	#endif
	#if defined( USE_ENVMAP ) && defined( STANDARD )
		float dotNV = saturate( dot( geometryNormal, geometryViewDir ) );
		reflectedLight.indirectSpecular *= computeSpecularOcclusion( dotNV, ambientOcclusion, material.roughness );
	#endif
#endif`,_v=`#ifdef USE_AOMAP
	uniform sampler2D aoMap;
	uniform float aoMapIntensity;
#endif`,yv=`#ifdef USE_BATCHING
	#if ! defined( GL_ANGLE_multi_draw )
	#define gl_DrawID _gl_DrawID
	uniform int _gl_DrawID;
	#endif
	uniform highp sampler2D batchingTexture;
	uniform highp usampler2D batchingIdTexture;
	mat4 getBatchingMatrix( const in float i ) {
		int size = textureSize( batchingTexture, 0 ).x;
		int j = int( i ) * 4;
		int x = j % size;
		int y = j / size;
		vec4 v1 = texelFetch( batchingTexture, ivec2( x, y ), 0 );
		vec4 v2 = texelFetch( batchingTexture, ivec2( x + 1, y ), 0 );
		vec4 v3 = texelFetch( batchingTexture, ivec2( x + 2, y ), 0 );
		vec4 v4 = texelFetch( batchingTexture, ivec2( x + 3, y ), 0 );
		return mat4( v1, v2, v3, v4 );
	}
	float getIndirectIndex( const in int i ) {
		int size = textureSize( batchingIdTexture, 0 ).x;
		int x = i % size;
		int y = i / size;
		return float( texelFetch( batchingIdTexture, ivec2( x, y ), 0 ).r );
	}
#endif
#ifdef USE_BATCHING_COLOR
	uniform sampler2D batchingColorTexture;
	vec3 getBatchingColor( const in float i ) {
		int size = textureSize( batchingColorTexture, 0 ).x;
		int j = int( i );
		int x = j % size;
		int y = j / size;
		return texelFetch( batchingColorTexture, ivec2( x, y ), 0 ).rgb;
	}
#endif`,Mv=`#ifdef USE_BATCHING
	mat4 batchingMatrix = getBatchingMatrix( getIndirectIndex( gl_DrawID ) );
#endif`,bv=`vec3 transformed = vec3( position );
#ifdef USE_ALPHAHASH
	vPosition = vec3( position );
#endif`,Sv=`vec3 objectNormal = vec3( normal );
#ifdef USE_TANGENT
	vec3 objectTangent = vec3( tangent.xyz );
#endif`,Ev=`float G_BlinnPhong_Implicit( ) {
	return 0.25;
}
float D_BlinnPhong( const in float shininess, const in float dotNH ) {
	return RECIPROCAL_PI * ( shininess * 0.5 + 1.0 ) * pow( dotNH, shininess );
}
vec3 BRDF_BlinnPhong( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in vec3 specularColor, const in float shininess ) {
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNH = saturate( dot( normal, halfDir ) );
	float dotVH = saturate( dot( viewDir, halfDir ) );
	vec3 F = F_Schlick( specularColor, 1.0, dotVH );
	float G = G_BlinnPhong_Implicit( );
	float D = D_BlinnPhong( shininess, dotNH );
	return F * ( G * D );
} // validated`,Tv=`#ifdef USE_IRIDESCENCE
	const mat3 XYZ_TO_REC709 = mat3(
		 3.2404542, -0.9692660,  0.0556434,
		-1.5371385,  1.8760108, -0.2040259,
		-0.4985314,  0.0415560,  1.0572252
	);
	vec3 Fresnel0ToIor( vec3 fresnel0 ) {
		vec3 sqrtF0 = sqrt( fresnel0 );
		return ( vec3( 1.0 ) + sqrtF0 ) / ( vec3( 1.0 ) - sqrtF0 );
	}
	vec3 IorToFresnel0( vec3 transmittedIor, float incidentIor ) {
		return pow2( ( transmittedIor - vec3( incidentIor ) ) / ( transmittedIor + vec3( incidentIor ) ) );
	}
	float IorToFresnel0( float transmittedIor, float incidentIor ) {
		return pow2( ( transmittedIor - incidentIor ) / ( transmittedIor + incidentIor ));
	}
	vec3 evalSensitivity( float OPD, vec3 shift ) {
		float phase = 2.0 * PI * OPD * 1.0e-9;
		vec3 val = vec3( 5.4856e-13, 4.4201e-13, 5.2481e-13 );
		vec3 pos = vec3( 1.6810e+06, 1.7953e+06, 2.2084e+06 );
		vec3 var = vec3( 4.3278e+09, 9.3046e+09, 6.6121e+09 );
		vec3 xyz = val * sqrt( 2.0 * PI * var ) * cos( pos * phase + shift ) * exp( - pow2( phase ) * var );
		xyz.x += 9.7470e-14 * sqrt( 2.0 * PI * 4.5282e+09 ) * cos( 2.2399e+06 * phase + shift[ 0 ] ) * exp( - 4.5282e+09 * pow2( phase ) );
		xyz /= 1.0685e-7;
		vec3 rgb = XYZ_TO_REC709 * xyz;
		return rgb;
	}
	vec3 evalIridescence( float outsideIOR, float eta2, float cosTheta1, float thinFilmThickness, vec3 baseF0 ) {
		vec3 I;
		float iridescenceIOR = mix( outsideIOR, eta2, smoothstep( 0.0, 0.03, thinFilmThickness ) );
		float sinTheta2Sq = pow2( outsideIOR / iridescenceIOR ) * ( 1.0 - pow2( cosTheta1 ) );
		float cosTheta2Sq = 1.0 - sinTheta2Sq;
		if ( cosTheta2Sq < 0.0 ) {
			return vec3( 1.0 );
		}
		float cosTheta2 = sqrt( cosTheta2Sq );
		float R0 = IorToFresnel0( iridescenceIOR, outsideIOR );
		float R12 = F_Schlick( R0, 1.0, cosTheta1 );
		float T121 = 1.0 - R12;
		float phi12 = 0.0;
		if ( iridescenceIOR < outsideIOR ) phi12 = PI;
		float phi21 = PI - phi12;
		vec3 baseIOR = Fresnel0ToIor( clamp( baseF0, 0.0, 0.9999 ) );		vec3 R1 = IorToFresnel0( baseIOR, iridescenceIOR );
		vec3 R23 = F_Schlick( R1, 1.0, cosTheta2 );
		vec3 phi23 = vec3( 0.0 );
		if ( baseIOR[ 0 ] < iridescenceIOR ) phi23[ 0 ] = PI;
		if ( baseIOR[ 1 ] < iridescenceIOR ) phi23[ 1 ] = PI;
		if ( baseIOR[ 2 ] < iridescenceIOR ) phi23[ 2 ] = PI;
		float OPD = 2.0 * iridescenceIOR * thinFilmThickness * cosTheta2;
		vec3 phi = vec3( phi21 ) + phi23;
		vec3 R123 = clamp( R12 * R23, 1e-5, 0.9999 );
		vec3 r123 = sqrt( R123 );
		vec3 Rs = pow2( T121 ) * R23 / ( vec3( 1.0 ) - R123 );
		vec3 C0 = R12 + Rs;
		I = C0;
		vec3 Cm = Rs - T121;
		for ( int m = 1; m <= 2; ++ m ) {
			Cm *= r123;
			vec3 Sm = 2.0 * evalSensitivity( float( m ) * OPD, float( m ) * phi );
			I += Cm * Sm;
		}
		return max( I, vec3( 0.0 ) );
	}
#endif`,wv=`#ifdef USE_BUMPMAP
	uniform sampler2D bumpMap;
	uniform float bumpScale;
	vec2 dHdxy_fwd() {
		vec2 dSTdx = dFdx( vBumpMapUv );
		vec2 dSTdy = dFdy( vBumpMapUv );
		float Hll = bumpScale * texture2D( bumpMap, vBumpMapUv ).x;
		float dBx = bumpScale * texture2D( bumpMap, vBumpMapUv + dSTdx ).x - Hll;
		float dBy = bumpScale * texture2D( bumpMap, vBumpMapUv + dSTdy ).x - Hll;
		return vec2( dBx, dBy );
	}
	vec3 perturbNormalArb( vec3 surf_pos, vec3 surf_norm, vec2 dHdxy, float faceDirection ) {
		vec3 vSigmaX = normalize( dFdx( surf_pos.xyz ) );
		vec3 vSigmaY = normalize( dFdy( surf_pos.xyz ) );
		vec3 vN = surf_norm;
		vec3 R1 = cross( vSigmaY, vN );
		vec3 R2 = cross( vN, vSigmaX );
		float fDet = dot( vSigmaX, R1 ) * faceDirection;
		vec3 vGrad = sign( fDet ) * ( dHdxy.x * R1 + dHdxy.y * R2 );
		return normalize( abs( fDet ) * surf_norm - vGrad );
	}
#endif`,Av=`#if NUM_CLIPPING_PLANES > 0
	vec4 plane;
	#ifdef ALPHA_TO_COVERAGE
		float distanceToPlane, distanceGradient;
		float clipOpacity = 1.0;
		#pragma unroll_loop_start
		for ( int i = 0; i < UNION_CLIPPING_PLANES; i ++ ) {
			plane = clippingPlanes[ i ];
			distanceToPlane = - dot( vClipPosition, plane.xyz ) + plane.w;
			distanceGradient = fwidth( distanceToPlane ) / 2.0;
			clipOpacity *= smoothstep( - distanceGradient, distanceGradient, distanceToPlane );
			if ( clipOpacity == 0.0 ) discard;
		}
		#pragma unroll_loop_end
		#if UNION_CLIPPING_PLANES < NUM_CLIPPING_PLANES
			float unionClipOpacity = 1.0;
			#pragma unroll_loop_start
			for ( int i = UNION_CLIPPING_PLANES; i < NUM_CLIPPING_PLANES; i ++ ) {
				plane = clippingPlanes[ i ];
				distanceToPlane = - dot( vClipPosition, plane.xyz ) + plane.w;
				distanceGradient = fwidth( distanceToPlane ) / 2.0;
				unionClipOpacity *= 1.0 - smoothstep( - distanceGradient, distanceGradient, distanceToPlane );
			}
			#pragma unroll_loop_end
			clipOpacity *= 1.0 - unionClipOpacity;
		#endif
		diffuseColor.a *= clipOpacity;
		if ( diffuseColor.a == 0.0 ) discard;
	#else
		#pragma unroll_loop_start
		for ( int i = 0; i < UNION_CLIPPING_PLANES; i ++ ) {
			plane = clippingPlanes[ i ];
			if ( dot( vClipPosition, plane.xyz ) > plane.w ) discard;
		}
		#pragma unroll_loop_end
		#if UNION_CLIPPING_PLANES < NUM_CLIPPING_PLANES
			bool clipped = true;
			#pragma unroll_loop_start
			for ( int i = UNION_CLIPPING_PLANES; i < NUM_CLIPPING_PLANES; i ++ ) {
				plane = clippingPlanes[ i ];
				clipped = ( dot( vClipPosition, plane.xyz ) > plane.w ) && clipped;
			}
			#pragma unroll_loop_end
			if ( clipped ) discard;
		#endif
	#endif
#endif`,Rv=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
	uniform vec4 clippingPlanes[ NUM_CLIPPING_PLANES ];
#endif`,Cv=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
#endif`,Pv=`#if NUM_CLIPPING_PLANES > 0
	vClipPosition = - mvPosition.xyz;
#endif`,Iv=`#if defined( USE_COLOR_ALPHA )
	diffuseColor *= vColor;
#elif defined( USE_COLOR )
	diffuseColor.rgb *= vColor;
#endif`,Dv=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR )
	varying vec3 vColor;
#endif`,Lv=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	varying vec3 vColor;
#endif`,Uv=`#if defined( USE_COLOR_ALPHA )
	vColor = vec4( 1.0 );
#elif defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	vColor = vec3( 1.0 );
#endif
#ifdef USE_COLOR
	vColor *= color;
#endif
#ifdef USE_INSTANCING_COLOR
	vColor.xyz *= instanceColor.xyz;
#endif
#ifdef USE_BATCHING_COLOR
	vec3 batchingColor = getBatchingColor( getIndirectIndex( gl_DrawID ) );
	vColor.xyz *= batchingColor.xyz;
#endif`,Nv=`#define PI 3.141592653589793
#define PI2 6.283185307179586
#define PI_HALF 1.5707963267948966
#define RECIPROCAL_PI 0.3183098861837907
#define RECIPROCAL_PI2 0.15915494309189535
#define EPSILON 1e-6
#ifndef saturate
#define saturate( a ) clamp( a, 0.0, 1.0 )
#endif
#define whiteComplement( a ) ( 1.0 - saturate( a ) )
float pow2( const in float x ) { return x*x; }
vec3 pow2( const in vec3 x ) { return x*x; }
float pow3( const in float x ) { return x*x*x; }
float pow4( const in float x ) { float x2 = x*x; return x2*x2; }
float max3( const in vec3 v ) { return max( max( v.x, v.y ), v.z ); }
float average( const in vec3 v ) { return dot( v, vec3( 0.3333333 ) ); }
highp float rand( const in vec2 uv ) {
	const highp float a = 12.9898, b = 78.233, c = 43758.5453;
	highp float dt = dot( uv.xy, vec2( a,b ) ), sn = mod( dt, PI );
	return fract( sin( sn ) * c );
}
#ifdef HIGH_PRECISION
	float precisionSafeLength( vec3 v ) { return length( v ); }
#else
	float precisionSafeLength( vec3 v ) {
		float maxComponent = max3( abs( v ) );
		return length( v / maxComponent ) * maxComponent;
	}
#endif
struct IncidentLight {
	vec3 color;
	vec3 direction;
	bool visible;
};
struct ReflectedLight {
	vec3 directDiffuse;
	vec3 directSpecular;
	vec3 indirectDiffuse;
	vec3 indirectSpecular;
};
#ifdef USE_ALPHAHASH
	varying vec3 vPosition;
#endif
vec3 transformDirection( in vec3 dir, in mat4 matrix ) {
	return normalize( ( matrix * vec4( dir, 0.0 ) ).xyz );
}
vec3 inverseTransformDirection( in vec3 dir, in mat4 matrix ) {
	return normalize( ( vec4( dir, 0.0 ) * matrix ).xyz );
}
mat3 transposeMat3( const in mat3 m ) {
	mat3 tmp;
	tmp[ 0 ] = vec3( m[ 0 ].x, m[ 1 ].x, m[ 2 ].x );
	tmp[ 1 ] = vec3( m[ 0 ].y, m[ 1 ].y, m[ 2 ].y );
	tmp[ 2 ] = vec3( m[ 0 ].z, m[ 1 ].z, m[ 2 ].z );
	return tmp;
}
bool isPerspectiveMatrix( mat4 m ) {
	return m[ 2 ][ 3 ] == - 1.0;
}
vec2 equirectUv( in vec3 dir ) {
	float u = atan( dir.z, dir.x ) * RECIPROCAL_PI2 + 0.5;
	float v = asin( clamp( dir.y, - 1.0, 1.0 ) ) * RECIPROCAL_PI + 0.5;
	return vec2( u, v );
}
vec3 BRDF_Lambert( const in vec3 diffuseColor ) {
	return RECIPROCAL_PI * diffuseColor;
}
vec3 F_Schlick( const in vec3 f0, const in float f90, const in float dotVH ) {
	float fresnel = exp2( ( - 5.55473 * dotVH - 6.98316 ) * dotVH );
	return f0 * ( 1.0 - fresnel ) + ( f90 * fresnel );
}
float F_Schlick( const in float f0, const in float f90, const in float dotVH ) {
	float fresnel = exp2( ( - 5.55473 * dotVH - 6.98316 ) * dotVH );
	return f0 * ( 1.0 - fresnel ) + ( f90 * fresnel );
} // validated`,Ov=`#ifdef ENVMAP_TYPE_CUBE_UV
	#define cubeUV_minMipLevel 4.0
	#define cubeUV_minTileSize 16.0
	float getFace( vec3 direction ) {
		vec3 absDirection = abs( direction );
		float face = - 1.0;
		if ( absDirection.x > absDirection.z ) {
			if ( absDirection.x > absDirection.y )
				face = direction.x > 0.0 ? 0.0 : 3.0;
			else
				face = direction.y > 0.0 ? 1.0 : 4.0;
		} else {
			if ( absDirection.z > absDirection.y )
				face = direction.z > 0.0 ? 2.0 : 5.0;
			else
				face = direction.y > 0.0 ? 1.0 : 4.0;
		}
		return face;
	}
	vec2 getUV( vec3 direction, float face ) {
		vec2 uv;
		if ( face == 0.0 ) {
			uv = vec2( direction.z, direction.y ) / abs( direction.x );
		} else if ( face == 1.0 ) {
			uv = vec2( - direction.x, - direction.z ) / abs( direction.y );
		} else if ( face == 2.0 ) {
			uv = vec2( - direction.x, direction.y ) / abs( direction.z );
		} else if ( face == 3.0 ) {
			uv = vec2( - direction.z, direction.y ) / abs( direction.x );
		} else if ( face == 4.0 ) {
			uv = vec2( - direction.x, direction.z ) / abs( direction.y );
		} else {
			uv = vec2( direction.x, direction.y ) / abs( direction.z );
		}
		return 0.5 * ( uv + 1.0 );
	}
	vec3 bilinearCubeUV( sampler2D envMap, vec3 direction, float mipInt ) {
		float face = getFace( direction );
		float filterInt = max( cubeUV_minMipLevel - mipInt, 0.0 );
		mipInt = max( mipInt, cubeUV_minMipLevel );
		float faceSize = exp2( mipInt );
		highp vec2 uv = getUV( direction, face ) * ( faceSize - 2.0 ) + 1.0;
		if ( face > 2.0 ) {
			uv.y += faceSize;
			face -= 3.0;
		}
		uv.x += face * faceSize;
		uv.x += filterInt * 3.0 * cubeUV_minTileSize;
		uv.y += 4.0 * ( exp2( CUBEUV_MAX_MIP ) - faceSize );
		uv.x *= CUBEUV_TEXEL_WIDTH;
		uv.y *= CUBEUV_TEXEL_HEIGHT;
		#ifdef texture2DGradEXT
			return texture2DGradEXT( envMap, uv, vec2( 0.0 ), vec2( 0.0 ) ).rgb;
		#else
			return texture2D( envMap, uv ).rgb;
		#endif
	}
	#define cubeUV_r0 1.0
	#define cubeUV_m0 - 2.0
	#define cubeUV_r1 0.8
	#define cubeUV_m1 - 1.0
	#define cubeUV_r4 0.4
	#define cubeUV_m4 2.0
	#define cubeUV_r5 0.305
	#define cubeUV_m5 3.0
	#define cubeUV_r6 0.21
	#define cubeUV_m6 4.0
	float roughnessToMip( float roughness ) {
		float mip = 0.0;
		if ( roughness >= cubeUV_r1 ) {
			mip = ( cubeUV_r0 - roughness ) * ( cubeUV_m1 - cubeUV_m0 ) / ( cubeUV_r0 - cubeUV_r1 ) + cubeUV_m0;
		} else if ( roughness >= cubeUV_r4 ) {
			mip = ( cubeUV_r1 - roughness ) * ( cubeUV_m4 - cubeUV_m1 ) / ( cubeUV_r1 - cubeUV_r4 ) + cubeUV_m1;
		} else if ( roughness >= cubeUV_r5 ) {
			mip = ( cubeUV_r4 - roughness ) * ( cubeUV_m5 - cubeUV_m4 ) / ( cubeUV_r4 - cubeUV_r5 ) + cubeUV_m4;
		} else if ( roughness >= cubeUV_r6 ) {
			mip = ( cubeUV_r5 - roughness ) * ( cubeUV_m6 - cubeUV_m5 ) / ( cubeUV_r5 - cubeUV_r6 ) + cubeUV_m5;
		} else {
			mip = - 2.0 * log2( 1.16 * roughness );		}
		return mip;
	}
	vec4 textureCubeUV( sampler2D envMap, vec3 sampleDir, float roughness ) {
		float mip = clamp( roughnessToMip( roughness ), cubeUV_m0, CUBEUV_MAX_MIP );
		float mipF = fract( mip );
		float mipInt = floor( mip );
		vec3 color0 = bilinearCubeUV( envMap, sampleDir, mipInt );
		if ( mipF == 0.0 ) {
			return vec4( color0, 1.0 );
		} else {
			vec3 color1 = bilinearCubeUV( envMap, sampleDir, mipInt + 1.0 );
			return vec4( mix( color0, color1, mipF ), 1.0 );
		}
	}
#endif`,Fv=`vec3 transformedNormal = objectNormal;
#ifdef USE_TANGENT
	vec3 transformedTangent = objectTangent;
#endif
#ifdef USE_BATCHING
	mat3 bm = mat3( batchingMatrix );
	transformedNormal /= vec3( dot( bm[ 0 ], bm[ 0 ] ), dot( bm[ 1 ], bm[ 1 ] ), dot( bm[ 2 ], bm[ 2 ] ) );
	transformedNormal = bm * transformedNormal;
	#ifdef USE_TANGENT
		transformedTangent = bm * transformedTangent;
	#endif
#endif
#ifdef USE_INSTANCING
	mat3 im = mat3( instanceMatrix );
	transformedNormal /= vec3( dot( im[ 0 ], im[ 0 ] ), dot( im[ 1 ], im[ 1 ] ), dot( im[ 2 ], im[ 2 ] ) );
	transformedNormal = im * transformedNormal;
	#ifdef USE_TANGENT
		transformedTangent = im * transformedTangent;
	#endif
#endif
transformedNormal = normalMatrix * transformedNormal;
#ifdef FLIP_SIDED
	transformedNormal = - transformedNormal;
#endif
#ifdef USE_TANGENT
	transformedTangent = ( modelViewMatrix * vec4( transformedTangent, 0.0 ) ).xyz;
	#ifdef FLIP_SIDED
		transformedTangent = - transformedTangent;
	#endif
#endif`,Bv=`#ifdef USE_DISPLACEMENTMAP
	uniform sampler2D displacementMap;
	uniform float displacementScale;
	uniform float displacementBias;
#endif`,zv=`#ifdef USE_DISPLACEMENTMAP
	transformed += normalize( objectNormal ) * ( texture2D( displacementMap, vDisplacementMapUv ).x * displacementScale + displacementBias );
#endif`,kv=`#ifdef USE_EMISSIVEMAP
	vec4 emissiveColor = texture2D( emissiveMap, vEmissiveMapUv );
	#ifdef DECODE_VIDEO_TEXTURE_EMISSIVE
		emissiveColor = sRGBTransferEOTF( emissiveColor );
	#endif
	totalEmissiveRadiance *= emissiveColor.rgb;
#endif`,Hv=`#ifdef USE_EMISSIVEMAP
	uniform sampler2D emissiveMap;
#endif`,Vv="gl_FragColor = linearToOutputTexel( gl_FragColor );",Gv=`vec4 LinearTransferOETF( in vec4 value ) {
	return value;
}
vec4 sRGBTransferEOTF( in vec4 value ) {
	return vec4( mix( pow( value.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), value.rgb * 0.0773993808, vec3( lessThanEqual( value.rgb, vec3( 0.04045 ) ) ) ), value.a );
}
vec4 sRGBTransferOETF( in vec4 value ) {
	return vec4( mix( pow( value.rgb, vec3( 0.41666 ) ) * 1.055 - vec3( 0.055 ), value.rgb * 12.92, vec3( lessThanEqual( value.rgb, vec3( 0.0031308 ) ) ) ), value.a );
}`,Wv=`#ifdef USE_ENVMAP
	#ifdef ENV_WORLDPOS
		vec3 cameraToFrag;
		if ( isOrthographic ) {
			cameraToFrag = normalize( vec3( - viewMatrix[ 0 ][ 2 ], - viewMatrix[ 1 ][ 2 ], - viewMatrix[ 2 ][ 2 ] ) );
		} else {
			cameraToFrag = normalize( vWorldPosition - cameraPosition );
		}
		vec3 worldNormal = inverseTransformDirection( normal, viewMatrix );
		#ifdef ENVMAP_MODE_REFLECTION
			vec3 reflectVec = reflect( cameraToFrag, worldNormal );
		#else
			vec3 reflectVec = refract( cameraToFrag, worldNormal, refractionRatio );
		#endif
	#else
		vec3 reflectVec = vReflect;
	#endif
	#ifdef ENVMAP_TYPE_CUBE
		vec4 envColor = textureCube( envMap, envMapRotation * vec3( flipEnvMap * reflectVec.x, reflectVec.yz ) );
	#else
		vec4 envColor = vec4( 0.0 );
	#endif
	#ifdef ENVMAP_BLENDING_MULTIPLY
		outgoingLight = mix( outgoingLight, outgoingLight * envColor.xyz, specularStrength * reflectivity );
	#elif defined( ENVMAP_BLENDING_MIX )
		outgoingLight = mix( outgoingLight, envColor.xyz, specularStrength * reflectivity );
	#elif defined( ENVMAP_BLENDING_ADD )
		outgoingLight += envColor.xyz * specularStrength * reflectivity;
	#endif
#endif`,Xv=`#ifdef USE_ENVMAP
	uniform float envMapIntensity;
	uniform float flipEnvMap;
	uniform mat3 envMapRotation;
	#ifdef ENVMAP_TYPE_CUBE
		uniform samplerCube envMap;
	#else
		uniform sampler2D envMap;
	#endif
	
#endif`,Yv=`#ifdef USE_ENVMAP
	uniform float reflectivity;
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		varying vec3 vWorldPosition;
		uniform float refractionRatio;
	#else
		varying vec3 vReflect;
	#endif
#endif`,qv=`#ifdef USE_ENVMAP
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		
		varying vec3 vWorldPosition;
	#else
		varying vec3 vReflect;
		uniform float refractionRatio;
	#endif
#endif`,Zv=`#ifdef USE_ENVMAP
	#ifdef ENV_WORLDPOS
		vWorldPosition = worldPosition.xyz;
	#else
		vec3 cameraToVertex;
		if ( isOrthographic ) {
			cameraToVertex = normalize( vec3( - viewMatrix[ 0 ][ 2 ], - viewMatrix[ 1 ][ 2 ], - viewMatrix[ 2 ][ 2 ] ) );
		} else {
			cameraToVertex = normalize( worldPosition.xyz - cameraPosition );
		}
		vec3 worldNormal = inverseTransformDirection( transformedNormal, viewMatrix );
		#ifdef ENVMAP_MODE_REFLECTION
			vReflect = reflect( cameraToVertex, worldNormal );
		#else
			vReflect = refract( cameraToVertex, worldNormal, refractionRatio );
		#endif
	#endif
#endif`,Jv=`#ifdef USE_FOG
	vFogDepth = - mvPosition.z;
#endif`,Kv=`#ifdef USE_FOG
	varying float vFogDepth;
#endif`,jv=`#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
	#else
		float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
	#endif
	gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );
#endif`,Qv=`#ifdef USE_FOG
	uniform vec3 fogColor;
	varying float vFogDepth;
	#ifdef FOG_EXP2
		uniform float fogDensity;
	#else
		uniform float fogNear;
		uniform float fogFar;
	#endif
#endif`,$v=`#ifdef USE_GRADIENTMAP
	uniform sampler2D gradientMap;
#endif
vec3 getGradientIrradiance( vec3 normal, vec3 lightDirection ) {
	float dotNL = dot( normal, lightDirection );
	vec2 coord = vec2( dotNL * 0.5 + 0.5, 0.0 );
	#ifdef USE_GRADIENTMAP
		return vec3( texture2D( gradientMap, coord ).r );
	#else
		vec2 fw = fwidth( coord ) * 0.5;
		return mix( vec3( 0.7 ), vec3( 1.0 ), smoothstep( 0.7 - fw.x, 0.7 + fw.x, coord.x ) );
	#endif
}`,t_=`#ifdef USE_LIGHTMAP
	uniform sampler2D lightMap;
	uniform float lightMapIntensity;
#endif`,e_=`LambertMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularStrength = specularStrength;`,n_=`varying vec3 vViewPosition;
struct LambertMaterial {
	vec3 diffuseColor;
	float specularStrength;
};
void RE_Direct_Lambert( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Lambert( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_Lambert
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Lambert`,i_=`uniform bool receiveShadow;
uniform vec3 ambientLightColor;
#if defined( USE_LIGHT_PROBES )
	uniform vec3 lightProbe[ 9 ];
#endif
vec3 shGetIrradianceAt( in vec3 normal, in vec3 shCoefficients[ 9 ] ) {
	float x = normal.x, y = normal.y, z = normal.z;
	vec3 result = shCoefficients[ 0 ] * 0.886227;
	result += shCoefficients[ 1 ] * 2.0 * 0.511664 * y;
	result += shCoefficients[ 2 ] * 2.0 * 0.511664 * z;
	result += shCoefficients[ 3 ] * 2.0 * 0.511664 * x;
	result += shCoefficients[ 4 ] * 2.0 * 0.429043 * x * y;
	result += shCoefficients[ 5 ] * 2.0 * 0.429043 * y * z;
	result += shCoefficients[ 6 ] * ( 0.743125 * z * z - 0.247708 );
	result += shCoefficients[ 7 ] * 2.0 * 0.429043 * x * z;
	result += shCoefficients[ 8 ] * 0.429043 * ( x * x - y * y );
	return result;
}
vec3 getLightProbeIrradiance( const in vec3 lightProbe[ 9 ], const in vec3 normal ) {
	vec3 worldNormal = inverseTransformDirection( normal, viewMatrix );
	vec3 irradiance = shGetIrradianceAt( worldNormal, lightProbe );
	return irradiance;
}
vec3 getAmbientLightIrradiance( const in vec3 ambientLightColor ) {
	vec3 irradiance = ambientLightColor;
	return irradiance;
}
float getDistanceAttenuation( const in float lightDistance, const in float cutoffDistance, const in float decayExponent ) {
	float distanceFalloff = 1.0 / max( pow( lightDistance, decayExponent ), 0.01 );
	if ( cutoffDistance > 0.0 ) {
		distanceFalloff *= pow2( saturate( 1.0 - pow4( lightDistance / cutoffDistance ) ) );
	}
	return distanceFalloff;
}
float getSpotAttenuation( const in float coneCosine, const in float penumbraCosine, const in float angleCosine ) {
	return smoothstep( coneCosine, penumbraCosine, angleCosine );
}
#if NUM_DIR_LIGHTS > 0
	struct DirectionalLight {
		vec3 direction;
		vec3 color;
	};
	uniform DirectionalLight directionalLights[ NUM_DIR_LIGHTS ];
	void getDirectionalLightInfo( const in DirectionalLight directionalLight, out IncidentLight light ) {
		light.color = directionalLight.color;
		light.direction = directionalLight.direction;
		light.visible = true;
	}
#endif
#if NUM_POINT_LIGHTS > 0
	struct PointLight {
		vec3 position;
		vec3 color;
		float distance;
		float decay;
	};
	uniform PointLight pointLights[ NUM_POINT_LIGHTS ];
	void getPointLightInfo( const in PointLight pointLight, const in vec3 geometryPosition, out IncidentLight light ) {
		vec3 lVector = pointLight.position - geometryPosition;
		light.direction = normalize( lVector );
		float lightDistance = length( lVector );
		light.color = pointLight.color;
		light.color *= getDistanceAttenuation( lightDistance, pointLight.distance, pointLight.decay );
		light.visible = ( light.color != vec3( 0.0 ) );
	}
#endif
#if NUM_SPOT_LIGHTS > 0
	struct SpotLight {
		vec3 position;
		vec3 direction;
		vec3 color;
		float distance;
		float decay;
		float coneCos;
		float penumbraCos;
	};
	uniform SpotLight spotLights[ NUM_SPOT_LIGHTS ];
	void getSpotLightInfo( const in SpotLight spotLight, const in vec3 geometryPosition, out IncidentLight light ) {
		vec3 lVector = spotLight.position - geometryPosition;
		light.direction = normalize( lVector );
		float angleCos = dot( light.direction, spotLight.direction );
		float spotAttenuation = getSpotAttenuation( spotLight.coneCos, spotLight.penumbraCos, angleCos );
		if ( spotAttenuation > 0.0 ) {
			float lightDistance = length( lVector );
			light.color = spotLight.color * spotAttenuation;
			light.color *= getDistanceAttenuation( lightDistance, spotLight.distance, spotLight.decay );
			light.visible = ( light.color != vec3( 0.0 ) );
		} else {
			light.color = vec3( 0.0 );
			light.visible = false;
		}
	}
#endif
#if NUM_RECT_AREA_LIGHTS > 0
	struct RectAreaLight {
		vec3 color;
		vec3 position;
		vec3 halfWidth;
		vec3 halfHeight;
	};
	uniform sampler2D ltc_1;	uniform sampler2D ltc_2;
	uniform RectAreaLight rectAreaLights[ NUM_RECT_AREA_LIGHTS ];
#endif
#if NUM_HEMI_LIGHTS > 0
	struct HemisphereLight {
		vec3 direction;
		vec3 skyColor;
		vec3 groundColor;
	};
	uniform HemisphereLight hemisphereLights[ NUM_HEMI_LIGHTS ];
	vec3 getHemisphereLightIrradiance( const in HemisphereLight hemiLight, const in vec3 normal ) {
		float dotNL = dot( normal, hemiLight.direction );
		float hemiDiffuseWeight = 0.5 * dotNL + 0.5;
		vec3 irradiance = mix( hemiLight.groundColor, hemiLight.skyColor, hemiDiffuseWeight );
		return irradiance;
	}
#endif`,s_=`#ifdef USE_ENVMAP
	vec3 getIBLIrradiance( const in vec3 normal ) {
		#ifdef ENVMAP_TYPE_CUBE_UV
			vec3 worldNormal = inverseTransformDirection( normal, viewMatrix );
			vec4 envMapColor = textureCubeUV( envMap, envMapRotation * worldNormal, 1.0 );
			return PI * envMapColor.rgb * envMapIntensity;
		#else
			return vec3( 0.0 );
		#endif
	}
	vec3 getIBLRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness ) {
		#ifdef ENVMAP_TYPE_CUBE_UV
			vec3 reflectVec = reflect( - viewDir, normal );
			reflectVec = normalize( mix( reflectVec, normal, roughness * roughness) );
			reflectVec = inverseTransformDirection( reflectVec, viewMatrix );
			vec4 envMapColor = textureCubeUV( envMap, envMapRotation * reflectVec, roughness );
			return envMapColor.rgb * envMapIntensity;
		#else
			return vec3( 0.0 );
		#endif
	}
	#ifdef USE_ANISOTROPY
		vec3 getIBLAnisotropyRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness, const in vec3 bitangent, const in float anisotropy ) {
			#ifdef ENVMAP_TYPE_CUBE_UV
				vec3 bentNormal = cross( bitangent, viewDir );
				bentNormal = normalize( cross( bentNormal, bitangent ) );
				bentNormal = normalize( mix( bentNormal, normal, pow2( pow2( 1.0 - anisotropy * ( 1.0 - roughness ) ) ) ) );
				return getIBLRadiance( viewDir, bentNormal, roughness );
			#else
				return vec3( 0.0 );
			#endif
		}
	#endif
#endif`,r_=`ToonMaterial material;
material.diffuseColor = diffuseColor.rgb;`,o_=`varying vec3 vViewPosition;
struct ToonMaterial {
	vec3 diffuseColor;
};
void RE_Direct_Toon( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in ToonMaterial material, inout ReflectedLight reflectedLight ) {
	vec3 irradiance = getGradientIrradiance( geometryNormal, directLight.direction ) * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Toon( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in ToonMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_Toon
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Toon`,a_=`BlinnPhongMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularColor = specular;
material.specularShininess = shininess;
material.specularStrength = specularStrength;`,l_=`varying vec3 vViewPosition;
struct BlinnPhongMaterial {
	vec3 diffuseColor;
	vec3 specularColor;
	float specularShininess;
	float specularStrength;
};
void RE_Direct_BlinnPhong( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in BlinnPhongMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
	reflectedLight.directSpecular += irradiance * BRDF_BlinnPhong( directLight.direction, geometryViewDir, geometryNormal, material.specularColor, material.specularShininess ) * material.specularStrength;
}
void RE_IndirectDiffuse_BlinnPhong( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in BlinnPhongMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_BlinnPhong
#define RE_IndirectDiffuse		RE_IndirectDiffuse_BlinnPhong`,c_=`PhysicalMaterial material;
material.diffuseColor = diffuseColor.rgb * ( 1.0 - metalnessFactor );
vec3 dxy = max( abs( dFdx( nonPerturbedNormal ) ), abs( dFdy( nonPerturbedNormal ) ) );
float geometryRoughness = max( max( dxy.x, dxy.y ), dxy.z );
material.roughness = max( roughnessFactor, 0.0525 );material.roughness += geometryRoughness;
material.roughness = min( material.roughness, 1.0 );
#ifdef IOR
	material.ior = ior;
	#ifdef USE_SPECULAR
		float specularIntensityFactor = specularIntensity;
		vec3 specularColorFactor = specularColor;
		#ifdef USE_SPECULAR_COLORMAP
			specularColorFactor *= texture2D( specularColorMap, vSpecularColorMapUv ).rgb;
		#endif
		#ifdef USE_SPECULAR_INTENSITYMAP
			specularIntensityFactor *= texture2D( specularIntensityMap, vSpecularIntensityMapUv ).a;
		#endif
		material.specularF90 = mix( specularIntensityFactor, 1.0, metalnessFactor );
	#else
		float specularIntensityFactor = 1.0;
		vec3 specularColorFactor = vec3( 1.0 );
		material.specularF90 = 1.0;
	#endif
	material.specularColor = mix( min( pow2( ( material.ior - 1.0 ) / ( material.ior + 1.0 ) ) * specularColorFactor, vec3( 1.0 ) ) * specularIntensityFactor, diffuseColor.rgb, metalnessFactor );
#else
	material.specularColor = mix( vec3( 0.04 ), diffuseColor.rgb, metalnessFactor );
	material.specularF90 = 1.0;
#endif
#ifdef USE_CLEARCOAT
	material.clearcoat = clearcoat;
	material.clearcoatRoughness = clearcoatRoughness;
	material.clearcoatF0 = vec3( 0.04 );
	material.clearcoatF90 = 1.0;
	#ifdef USE_CLEARCOATMAP
		material.clearcoat *= texture2D( clearcoatMap, vClearcoatMapUv ).x;
	#endif
	#ifdef USE_CLEARCOAT_ROUGHNESSMAP
		material.clearcoatRoughness *= texture2D( clearcoatRoughnessMap, vClearcoatRoughnessMapUv ).y;
	#endif
	material.clearcoat = saturate( material.clearcoat );	material.clearcoatRoughness = max( material.clearcoatRoughness, 0.0525 );
	material.clearcoatRoughness += geometryRoughness;
	material.clearcoatRoughness = min( material.clearcoatRoughness, 1.0 );
#endif
#ifdef USE_DISPERSION
	material.dispersion = dispersion;
#endif
#ifdef USE_IRIDESCENCE
	material.iridescence = iridescence;
	material.iridescenceIOR = iridescenceIOR;
	#ifdef USE_IRIDESCENCEMAP
		material.iridescence *= texture2D( iridescenceMap, vIridescenceMapUv ).r;
	#endif
	#ifdef USE_IRIDESCENCE_THICKNESSMAP
		material.iridescenceThickness = (iridescenceThicknessMaximum - iridescenceThicknessMinimum) * texture2D( iridescenceThicknessMap, vIridescenceThicknessMapUv ).g + iridescenceThicknessMinimum;
	#else
		material.iridescenceThickness = iridescenceThicknessMaximum;
	#endif
#endif
#ifdef USE_SHEEN
	material.sheenColor = sheenColor;
	#ifdef USE_SHEEN_COLORMAP
		material.sheenColor *= texture2D( sheenColorMap, vSheenColorMapUv ).rgb;
	#endif
	material.sheenRoughness = clamp( sheenRoughness, 0.07, 1.0 );
	#ifdef USE_SHEEN_ROUGHNESSMAP
		material.sheenRoughness *= texture2D( sheenRoughnessMap, vSheenRoughnessMapUv ).a;
	#endif
#endif
#ifdef USE_ANISOTROPY
	#ifdef USE_ANISOTROPYMAP
		mat2 anisotropyMat = mat2( anisotropyVector.x, anisotropyVector.y, - anisotropyVector.y, anisotropyVector.x );
		vec3 anisotropyPolar = texture2D( anisotropyMap, vAnisotropyMapUv ).rgb;
		vec2 anisotropyV = anisotropyMat * normalize( 2.0 * anisotropyPolar.rg - vec2( 1.0 ) ) * anisotropyPolar.b;
	#else
		vec2 anisotropyV = anisotropyVector;
	#endif
	material.anisotropy = length( anisotropyV );
	if( material.anisotropy == 0.0 ) {
		anisotropyV = vec2( 1.0, 0.0 );
	} else {
		anisotropyV /= material.anisotropy;
		material.anisotropy = saturate( material.anisotropy );
	}
	material.alphaT = mix( pow2( material.roughness ), 1.0, pow2( material.anisotropy ) );
	material.anisotropyT = tbn[ 0 ] * anisotropyV.x + tbn[ 1 ] * anisotropyV.y;
	material.anisotropyB = tbn[ 1 ] * anisotropyV.x - tbn[ 0 ] * anisotropyV.y;
#endif`,h_=`struct PhysicalMaterial {
	vec3 diffuseColor;
	float roughness;
	vec3 specularColor;
	float specularF90;
	float dispersion;
	#ifdef USE_CLEARCOAT
		float clearcoat;
		float clearcoatRoughness;
		vec3 clearcoatF0;
		float clearcoatF90;
	#endif
	#ifdef USE_IRIDESCENCE
		float iridescence;
		float iridescenceIOR;
		float iridescenceThickness;
		vec3 iridescenceFresnel;
		vec3 iridescenceF0;
	#endif
	#ifdef USE_SHEEN
		vec3 sheenColor;
		float sheenRoughness;
	#endif
	#ifdef IOR
		float ior;
	#endif
	#ifdef USE_TRANSMISSION
		float transmission;
		float transmissionAlpha;
		float thickness;
		float attenuationDistance;
		vec3 attenuationColor;
	#endif
	#ifdef USE_ANISOTROPY
		float anisotropy;
		float alphaT;
		vec3 anisotropyT;
		vec3 anisotropyB;
	#endif
};
vec3 clearcoatSpecularDirect = vec3( 0.0 );
vec3 clearcoatSpecularIndirect = vec3( 0.0 );
vec3 sheenSpecularDirect = vec3( 0.0 );
vec3 sheenSpecularIndirect = vec3(0.0 );
vec3 Schlick_to_F0( const in vec3 f, const in float f90, const in float dotVH ) {
    float x = clamp( 1.0 - dotVH, 0.0, 1.0 );
    float x2 = x * x;
    float x5 = clamp( x * x2 * x2, 0.0, 0.9999 );
    return ( f - vec3( f90 ) * x5 ) / ( 1.0 - x5 );
}
float V_GGX_SmithCorrelated( const in float alpha, const in float dotNL, const in float dotNV ) {
	float a2 = pow2( alpha );
	float gv = dotNL * sqrt( a2 + ( 1.0 - a2 ) * pow2( dotNV ) );
	float gl = dotNV * sqrt( a2 + ( 1.0 - a2 ) * pow2( dotNL ) );
	return 0.5 / max( gv + gl, EPSILON );
}
float D_GGX( const in float alpha, const in float dotNH ) {
	float a2 = pow2( alpha );
	float denom = pow2( dotNH ) * ( a2 - 1.0 ) + 1.0;
	return RECIPROCAL_PI * a2 / pow2( denom );
}
#ifdef USE_ANISOTROPY
	float V_GGX_SmithCorrelated_Anisotropic( const in float alphaT, const in float alphaB, const in float dotTV, const in float dotBV, const in float dotTL, const in float dotBL, const in float dotNV, const in float dotNL ) {
		float gv = dotNL * length( vec3( alphaT * dotTV, alphaB * dotBV, dotNV ) );
		float gl = dotNV * length( vec3( alphaT * dotTL, alphaB * dotBL, dotNL ) );
		float v = 0.5 / ( gv + gl );
		return saturate(v);
	}
	float D_GGX_Anisotropic( const in float alphaT, const in float alphaB, const in float dotNH, const in float dotTH, const in float dotBH ) {
		float a2 = alphaT * alphaB;
		highp vec3 v = vec3( alphaB * dotTH, alphaT * dotBH, a2 * dotNH );
		highp float v2 = dot( v, v );
		float w2 = a2 / v2;
		return RECIPROCAL_PI * a2 * pow2 ( w2 );
	}
#endif
#ifdef USE_CLEARCOAT
	vec3 BRDF_GGX_Clearcoat( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in PhysicalMaterial material) {
		vec3 f0 = material.clearcoatF0;
		float f90 = material.clearcoatF90;
		float roughness = material.clearcoatRoughness;
		float alpha = pow2( roughness );
		vec3 halfDir = normalize( lightDir + viewDir );
		float dotNL = saturate( dot( normal, lightDir ) );
		float dotNV = saturate( dot( normal, viewDir ) );
		float dotNH = saturate( dot( normal, halfDir ) );
		float dotVH = saturate( dot( viewDir, halfDir ) );
		vec3 F = F_Schlick( f0, f90, dotVH );
		float V = V_GGX_SmithCorrelated( alpha, dotNL, dotNV );
		float D = D_GGX( alpha, dotNH );
		return F * ( V * D );
	}
#endif
vec3 BRDF_GGX( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in PhysicalMaterial material ) {
	vec3 f0 = material.specularColor;
	float f90 = material.specularF90;
	float roughness = material.roughness;
	float alpha = pow2( roughness );
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNL = saturate( dot( normal, lightDir ) );
	float dotNV = saturate( dot( normal, viewDir ) );
	float dotNH = saturate( dot( normal, halfDir ) );
	float dotVH = saturate( dot( viewDir, halfDir ) );
	vec3 F = F_Schlick( f0, f90, dotVH );
	#ifdef USE_IRIDESCENCE
		F = mix( F, material.iridescenceFresnel, material.iridescence );
	#endif
	#ifdef USE_ANISOTROPY
		float dotTL = dot( material.anisotropyT, lightDir );
		float dotTV = dot( material.anisotropyT, viewDir );
		float dotTH = dot( material.anisotropyT, halfDir );
		float dotBL = dot( material.anisotropyB, lightDir );
		float dotBV = dot( material.anisotropyB, viewDir );
		float dotBH = dot( material.anisotropyB, halfDir );
		float V = V_GGX_SmithCorrelated_Anisotropic( material.alphaT, alpha, dotTV, dotBV, dotTL, dotBL, dotNV, dotNL );
		float D = D_GGX_Anisotropic( material.alphaT, alpha, dotNH, dotTH, dotBH );
	#else
		float V = V_GGX_SmithCorrelated( alpha, dotNL, dotNV );
		float D = D_GGX( alpha, dotNH );
	#endif
	return F * ( V * D );
}
vec2 LTC_Uv( const in vec3 N, const in vec3 V, const in float roughness ) {
	const float LUT_SIZE = 64.0;
	const float LUT_SCALE = ( LUT_SIZE - 1.0 ) / LUT_SIZE;
	const float LUT_BIAS = 0.5 / LUT_SIZE;
	float dotNV = saturate( dot( N, V ) );
	vec2 uv = vec2( roughness, sqrt( 1.0 - dotNV ) );
	uv = uv * LUT_SCALE + LUT_BIAS;
	return uv;
}
float LTC_ClippedSphereFormFactor( const in vec3 f ) {
	float l = length( f );
	return max( ( l * l + f.z ) / ( l + 1.0 ), 0.0 );
}
vec3 LTC_EdgeVectorFormFactor( const in vec3 v1, const in vec3 v2 ) {
	float x = dot( v1, v2 );
	float y = abs( x );
	float a = 0.8543985 + ( 0.4965155 + 0.0145206 * y ) * y;
	float b = 3.4175940 + ( 4.1616724 + y ) * y;
	float v = a / b;
	float theta_sintheta = ( x > 0.0 ) ? v : 0.5 * inversesqrt( max( 1.0 - x * x, 1e-7 ) ) - v;
	return cross( v1, v2 ) * theta_sintheta;
}
vec3 LTC_Evaluate( const in vec3 N, const in vec3 V, const in vec3 P, const in mat3 mInv, const in vec3 rectCoords[ 4 ] ) {
	vec3 v1 = rectCoords[ 1 ] - rectCoords[ 0 ];
	vec3 v2 = rectCoords[ 3 ] - rectCoords[ 0 ];
	vec3 lightNormal = cross( v1, v2 );
	if( dot( lightNormal, P - rectCoords[ 0 ] ) < 0.0 ) return vec3( 0.0 );
	vec3 T1, T2;
	T1 = normalize( V - N * dot( V, N ) );
	T2 = - cross( N, T1 );
	mat3 mat = mInv * transposeMat3( mat3( T1, T2, N ) );
	vec3 coords[ 4 ];
	coords[ 0 ] = mat * ( rectCoords[ 0 ] - P );
	coords[ 1 ] = mat * ( rectCoords[ 1 ] - P );
	coords[ 2 ] = mat * ( rectCoords[ 2 ] - P );
	coords[ 3 ] = mat * ( rectCoords[ 3 ] - P );
	coords[ 0 ] = normalize( coords[ 0 ] );
	coords[ 1 ] = normalize( coords[ 1 ] );
	coords[ 2 ] = normalize( coords[ 2 ] );
	coords[ 3 ] = normalize( coords[ 3 ] );
	vec3 vectorFormFactor = vec3( 0.0 );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 0 ], coords[ 1 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 1 ], coords[ 2 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 2 ], coords[ 3 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 3 ], coords[ 0 ] );
	float result = LTC_ClippedSphereFormFactor( vectorFormFactor );
	return vec3( result );
}
#if defined( USE_SHEEN )
float D_Charlie( float roughness, float dotNH ) {
	float alpha = pow2( roughness );
	float invAlpha = 1.0 / alpha;
	float cos2h = dotNH * dotNH;
	float sin2h = max( 1.0 - cos2h, 0.0078125 );
	return ( 2.0 + invAlpha ) * pow( sin2h, invAlpha * 0.5 ) / ( 2.0 * PI );
}
float V_Neubelt( float dotNV, float dotNL ) {
	return saturate( 1.0 / ( 4.0 * ( dotNL + dotNV - dotNL * dotNV ) ) );
}
vec3 BRDF_Sheen( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, vec3 sheenColor, const in float sheenRoughness ) {
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNL = saturate( dot( normal, lightDir ) );
	float dotNV = saturate( dot( normal, viewDir ) );
	float dotNH = saturate( dot( normal, halfDir ) );
	float D = D_Charlie( sheenRoughness, dotNH );
	float V = V_Neubelt( dotNV, dotNL );
	return sheenColor * ( D * V );
}
#endif
float IBLSheenBRDF( const in vec3 normal, const in vec3 viewDir, const in float roughness ) {
	float dotNV = saturate( dot( normal, viewDir ) );
	float r2 = roughness * roughness;
	float a = roughness < 0.25 ? -339.2 * r2 + 161.4 * roughness - 25.9 : -8.48 * r2 + 14.3 * roughness - 9.95;
	float b = roughness < 0.25 ? 44.0 * r2 - 23.7 * roughness + 3.26 : 1.97 * r2 - 3.27 * roughness + 0.72;
	float DG = exp( a * dotNV + b ) + ( roughness < 0.25 ? 0.0 : 0.1 * ( roughness - 0.25 ) );
	return saturate( DG * RECIPROCAL_PI );
}
vec2 DFGApprox( const in vec3 normal, const in vec3 viewDir, const in float roughness ) {
	float dotNV = saturate( dot( normal, viewDir ) );
	const vec4 c0 = vec4( - 1, - 0.0275, - 0.572, 0.022 );
	const vec4 c1 = vec4( 1, 0.0425, 1.04, - 0.04 );
	vec4 r = roughness * c0 + c1;
	float a004 = min( r.x * r.x, exp2( - 9.28 * dotNV ) ) * r.x + r.y;
	vec2 fab = vec2( - 1.04, 1.04 ) * a004 + r.zw;
	return fab;
}
vec3 EnvironmentBRDF( const in vec3 normal, const in vec3 viewDir, const in vec3 specularColor, const in float specularF90, const in float roughness ) {
	vec2 fab = DFGApprox( normal, viewDir, roughness );
	return specularColor * fab.x + specularF90 * fab.y;
}
#ifdef USE_IRIDESCENCE
void computeMultiscatteringIridescence( const in vec3 normal, const in vec3 viewDir, const in vec3 specularColor, const in float specularF90, const in float iridescence, const in vec3 iridescenceF0, const in float roughness, inout vec3 singleScatter, inout vec3 multiScatter ) {
#else
void computeMultiscattering( const in vec3 normal, const in vec3 viewDir, const in vec3 specularColor, const in float specularF90, const in float roughness, inout vec3 singleScatter, inout vec3 multiScatter ) {
#endif
	vec2 fab = DFGApprox( normal, viewDir, roughness );
	#ifdef USE_IRIDESCENCE
		vec3 Fr = mix( specularColor, iridescenceF0, iridescence );
	#else
		vec3 Fr = specularColor;
	#endif
	vec3 FssEss = Fr * fab.x + specularF90 * fab.y;
	float Ess = fab.x + fab.y;
	float Ems = 1.0 - Ess;
	vec3 Favg = Fr + ( 1.0 - Fr ) * 0.047619;	vec3 Fms = FssEss * Favg / ( 1.0 - Ems * Favg );
	singleScatter += FssEss;
	multiScatter += Fms * Ems;
}
#if NUM_RECT_AREA_LIGHTS > 0
	void RE_Direct_RectArea_Physical( const in RectAreaLight rectAreaLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
		vec3 normal = geometryNormal;
		vec3 viewDir = geometryViewDir;
		vec3 position = geometryPosition;
		vec3 lightPos = rectAreaLight.position;
		vec3 halfWidth = rectAreaLight.halfWidth;
		vec3 halfHeight = rectAreaLight.halfHeight;
		vec3 lightColor = rectAreaLight.color;
		float roughness = material.roughness;
		vec3 rectCoords[ 4 ];
		rectCoords[ 0 ] = lightPos + halfWidth - halfHeight;		rectCoords[ 1 ] = lightPos - halfWidth - halfHeight;
		rectCoords[ 2 ] = lightPos - halfWidth + halfHeight;
		rectCoords[ 3 ] = lightPos + halfWidth + halfHeight;
		vec2 uv = LTC_Uv( normal, viewDir, roughness );
		vec4 t1 = texture2D( ltc_1, uv );
		vec4 t2 = texture2D( ltc_2, uv );
		mat3 mInv = mat3(
			vec3( t1.x, 0, t1.y ),
			vec3(    0, 1,    0 ),
			vec3( t1.z, 0, t1.w )
		);
		vec3 fresnel = ( material.specularColor * t2.x + ( vec3( 1.0 ) - material.specularColor ) * t2.y );
		reflectedLight.directSpecular += lightColor * fresnel * LTC_Evaluate( normal, viewDir, position, mInv, rectCoords );
		reflectedLight.directDiffuse += lightColor * material.diffuseColor * LTC_Evaluate( normal, viewDir, position, mat3( 1.0 ), rectCoords );
	}
#endif
void RE_Direct_Physical( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	#ifdef USE_CLEARCOAT
		float dotNLcc = saturate( dot( geometryClearcoatNormal, directLight.direction ) );
		vec3 ccIrradiance = dotNLcc * directLight.color;
		clearcoatSpecularDirect += ccIrradiance * BRDF_GGX_Clearcoat( directLight.direction, geometryViewDir, geometryClearcoatNormal, material );
	#endif
	#ifdef USE_SHEEN
		sheenSpecularDirect += irradiance * BRDF_Sheen( directLight.direction, geometryViewDir, geometryNormal, material.sheenColor, material.sheenRoughness );
	#endif
	reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Physical( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectSpecular_Physical( const in vec3 radiance, const in vec3 irradiance, const in vec3 clearcoatRadiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight) {
	#ifdef USE_CLEARCOAT
		clearcoatSpecularIndirect += clearcoatRadiance * EnvironmentBRDF( geometryClearcoatNormal, geometryViewDir, material.clearcoatF0, material.clearcoatF90, material.clearcoatRoughness );
	#endif
	#ifdef USE_SHEEN
		sheenSpecularIndirect += irradiance * material.sheenColor * IBLSheenBRDF( geometryNormal, geometryViewDir, material.sheenRoughness );
	#endif
	vec3 singleScattering = vec3( 0.0 );
	vec3 multiScattering = vec3( 0.0 );
	vec3 cosineWeightedIrradiance = irradiance * RECIPROCAL_PI;
	#ifdef USE_IRIDESCENCE
		computeMultiscatteringIridescence( geometryNormal, geometryViewDir, material.specularColor, material.specularF90, material.iridescence, material.iridescenceFresnel, material.roughness, singleScattering, multiScattering );
	#else
		computeMultiscattering( geometryNormal, geometryViewDir, material.specularColor, material.specularF90, material.roughness, singleScattering, multiScattering );
	#endif
	vec3 totalScattering = singleScattering + multiScattering;
	vec3 diffuse = material.diffuseColor * ( 1.0 - max( max( totalScattering.r, totalScattering.g ), totalScattering.b ) );
	reflectedLight.indirectSpecular += radiance * singleScattering;
	reflectedLight.indirectSpecular += multiScattering * cosineWeightedIrradiance;
	reflectedLight.indirectDiffuse += diffuse * cosineWeightedIrradiance;
}
#define RE_Direct				RE_Direct_Physical
#define RE_Direct_RectArea		RE_Direct_RectArea_Physical
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Physical
#define RE_IndirectSpecular		RE_IndirectSpecular_Physical
float computeSpecularOcclusion( const in float dotNV, const in float ambientOcclusion, const in float roughness ) {
	return saturate( pow( dotNV + ambientOcclusion, exp2( - 16.0 * roughness - 1.0 ) ) - 1.0 + ambientOcclusion );
}`,u_=`
vec3 geometryPosition = - vViewPosition;
vec3 geometryNormal = normal;
vec3 geometryViewDir = ( isOrthographic ) ? vec3( 0, 0, 1 ) : normalize( vViewPosition );
vec3 geometryClearcoatNormal = vec3( 0.0 );
#ifdef USE_CLEARCOAT
	geometryClearcoatNormal = clearcoatNormal;
#endif
#ifdef USE_IRIDESCENCE
	float dotNVi = saturate( dot( normal, geometryViewDir ) );
	if ( material.iridescenceThickness == 0.0 ) {
		material.iridescence = 0.0;
	} else {
		material.iridescence = saturate( material.iridescence );
	}
	if ( material.iridescence > 0.0 ) {
		material.iridescenceFresnel = evalIridescence( 1.0, material.iridescenceIOR, dotNVi, material.iridescenceThickness, material.specularColor );
		material.iridescenceF0 = Schlick_to_F0( material.iridescenceFresnel, 1.0, dotNVi );
	}
#endif
IncidentLight directLight;
#if ( NUM_POINT_LIGHTS > 0 ) && defined( RE_Direct )
	PointLight pointLight;
	#if defined( USE_SHADOWMAP ) && NUM_POINT_LIGHT_SHADOWS > 0
	PointLightShadow pointLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_POINT_LIGHTS; i ++ ) {
		pointLight = pointLights[ i ];
		getPointLightInfo( pointLight, geometryPosition, directLight );
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_POINT_LIGHT_SHADOWS )
		pointLightShadow = pointLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getPointShadow( pointShadowMap[ i ], pointLightShadow.shadowMapSize, pointLightShadow.shadowIntensity, pointLightShadow.shadowBias, pointLightShadow.shadowRadius, vPointShadowCoord[ i ], pointLightShadow.shadowCameraNear, pointLightShadow.shadowCameraFar ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_SPOT_LIGHTS > 0 ) && defined( RE_Direct )
	SpotLight spotLight;
	vec4 spotColor;
	vec3 spotLightCoord;
	bool inSpotLightMap;
	#if defined( USE_SHADOWMAP ) && NUM_SPOT_LIGHT_SHADOWS > 0
	SpotLightShadow spotLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHTS; i ++ ) {
		spotLight = spotLights[ i ];
		getSpotLightInfo( spotLight, geometryPosition, directLight );
		#if ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS )
		#define SPOT_LIGHT_MAP_INDEX UNROLLED_LOOP_INDEX
		#elif ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
		#define SPOT_LIGHT_MAP_INDEX NUM_SPOT_LIGHT_MAPS
		#else
		#define SPOT_LIGHT_MAP_INDEX ( UNROLLED_LOOP_INDEX - NUM_SPOT_LIGHT_SHADOWS + NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS )
		#endif
		#if ( SPOT_LIGHT_MAP_INDEX < NUM_SPOT_LIGHT_MAPS )
			spotLightCoord = vSpotLightCoord[ i ].xyz / vSpotLightCoord[ i ].w;
			inSpotLightMap = all( lessThan( abs( spotLightCoord * 2. - 1. ), vec3( 1.0 ) ) );
			spotColor = texture2D( spotLightMap[ SPOT_LIGHT_MAP_INDEX ], spotLightCoord.xy );
			directLight.color = inSpotLightMap ? directLight.color * spotColor.rgb : directLight.color;
		#endif
		#undef SPOT_LIGHT_MAP_INDEX
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
		spotLightShadow = spotLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( spotShadowMap[ i ], spotLightShadow.shadowMapSize, spotLightShadow.shadowIntensity, spotLightShadow.shadowBias, spotLightShadow.shadowRadius, vSpotLightCoord[ i ] ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
	DirectionalLight directionalLight;
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	DirectionalLightShadow directionalLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_DIR_LIGHTS; i ++ ) {
		directionalLight = directionalLights[ i ];
		getDirectionalLightInfo( directionalLight, directLight );
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_DIR_LIGHT_SHADOWS )
		directionalLightShadow = directionalLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap[ i ], directionalLightShadow.shadowMapSize, directionalLightShadow.shadowIntensity, directionalLightShadow.shadowBias, directionalLightShadow.shadowRadius, vDirectionalShadowCoord[ i ] ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_RECT_AREA_LIGHTS > 0 ) && defined( RE_Direct_RectArea )
	RectAreaLight rectAreaLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_RECT_AREA_LIGHTS; i ++ ) {
		rectAreaLight = rectAreaLights[ i ];
		RE_Direct_RectArea( rectAreaLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if defined( RE_IndirectDiffuse )
	vec3 iblIrradiance = vec3( 0.0 );
	vec3 irradiance = getAmbientLightIrradiance( ambientLightColor );
	#if defined( USE_LIGHT_PROBES )
		irradiance += getLightProbeIrradiance( lightProbe, geometryNormal );
	#endif
	#if ( NUM_HEMI_LIGHTS > 0 )
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_HEMI_LIGHTS; i ++ ) {
			irradiance += getHemisphereLightIrradiance( hemisphereLights[ i ], geometryNormal );
		}
		#pragma unroll_loop_end
	#endif
#endif
#if defined( RE_IndirectSpecular )
	vec3 radiance = vec3( 0.0 );
	vec3 clearcoatRadiance = vec3( 0.0 );
#endif`,d_=`#if defined( RE_IndirectDiffuse )
	#ifdef USE_LIGHTMAP
		vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );
		vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity;
		irradiance += lightMapIrradiance;
	#endif
	#if defined( USE_ENVMAP ) && defined( STANDARD ) && defined( ENVMAP_TYPE_CUBE_UV )
		iblIrradiance += getIBLIrradiance( geometryNormal );
	#endif
#endif
#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
	#ifdef USE_ANISOTROPY
		radiance += getIBLAnisotropyRadiance( geometryViewDir, geometryNormal, material.roughness, material.anisotropyB, material.anisotropy );
	#else
		radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );
	#endif
	#ifdef USE_CLEARCOAT
		clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness );
	#endif
#endif`,f_=`#if defined( RE_IndirectDiffuse )
	RE_IndirectDiffuse( irradiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#if defined( RE_IndirectSpecular )
	RE_IndirectSpecular( radiance, iblIrradiance, clearcoatRadiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif`,p_=`#if defined( USE_LOGDEPTHBUF )
	gl_FragDepth = vIsPerspective == 0.0 ? gl_FragCoord.z : log2( vFragDepth ) * logDepthBufFC * 0.5;
#endif`,m_=`#if defined( USE_LOGDEPTHBUF )
	uniform float logDepthBufFC;
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,g_=`#ifdef USE_LOGDEPTHBUF
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,x_=`#ifdef USE_LOGDEPTHBUF
	vFragDepth = 1.0 + gl_Position.w;
	vIsPerspective = float( isPerspectiveMatrix( projectionMatrix ) );
#endif`,v_=`#ifdef USE_MAP
	vec4 sampledDiffuseColor = texture2D( map, vMapUv );
	#ifdef DECODE_VIDEO_TEXTURE
		sampledDiffuseColor = sRGBTransferEOTF( sampledDiffuseColor );
	#endif
	diffuseColor *= sampledDiffuseColor;
#endif`,__=`#ifdef USE_MAP
	uniform sampler2D map;
#endif`,y_=`#if defined( USE_MAP ) || defined( USE_ALPHAMAP )
	#if defined( USE_POINTS_UV )
		vec2 uv = vUv;
	#else
		vec2 uv = ( uvTransform * vec3( gl_PointCoord.x, 1.0 - gl_PointCoord.y, 1 ) ).xy;
	#endif
#endif
#ifdef USE_MAP
	diffuseColor *= texture2D( map, uv );
#endif
#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, uv ).g;
#endif`,M_=`#if defined( USE_POINTS_UV )
	varying vec2 vUv;
#else
	#if defined( USE_MAP ) || defined( USE_ALPHAMAP )
		uniform mat3 uvTransform;
	#endif
#endif
#ifdef USE_MAP
	uniform sampler2D map;
#endif
#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif`,b_=`float metalnessFactor = metalness;
#ifdef USE_METALNESSMAP
	vec4 texelMetalness = texture2D( metalnessMap, vMetalnessMapUv );
	metalnessFactor *= texelMetalness.b;
#endif`,S_=`#ifdef USE_METALNESSMAP
	uniform sampler2D metalnessMap;
#endif`,E_=`#ifdef USE_INSTANCING_MORPH
	float morphTargetInfluences[ MORPHTARGETS_COUNT ];
	float morphTargetBaseInfluence = texelFetch( morphTexture, ivec2( 0, gl_InstanceID ), 0 ).r;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		morphTargetInfluences[i] =  texelFetch( morphTexture, ivec2( i + 1, gl_InstanceID ), 0 ).r;
	}
#endif`,T_=`#if defined( USE_MORPHCOLORS )
	vColor *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		#if defined( USE_COLOR_ALPHA )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ) * morphTargetInfluences[ i ];
		#elif defined( USE_COLOR )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ).rgb * morphTargetInfluences[ i ];
		#endif
	}
#endif`,w_=`#ifdef USE_MORPHNORMALS
	objectNormal *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) objectNormal += getMorph( gl_VertexID, i, 1 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,A_=`#ifdef USE_MORPHTARGETS
	#ifndef USE_INSTANCING_MORPH
		uniform float morphTargetBaseInfluence;
		uniform float morphTargetInfluences[ MORPHTARGETS_COUNT ];
	#endif
	uniform sampler2DArray morphTargetsTexture;
	uniform ivec2 morphTargetsTextureSize;
	vec4 getMorph( const in int vertexIndex, const in int morphTargetIndex, const in int offset ) {
		int texelIndex = vertexIndex * MORPHTARGETS_TEXTURE_STRIDE + offset;
		int y = texelIndex / morphTargetsTextureSize.x;
		int x = texelIndex - y * morphTargetsTextureSize.x;
		ivec3 morphUV = ivec3( x, y, morphTargetIndex );
		return texelFetch( morphTargetsTexture, morphUV, 0 );
	}
#endif`,R_=`#ifdef USE_MORPHTARGETS
	transformed *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) transformed += getMorph( gl_VertexID, i, 0 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,C_=`float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;
#ifdef FLAT_SHADED
	vec3 fdx = dFdx( vViewPosition );
	vec3 fdy = dFdy( vViewPosition );
	vec3 normal = normalize( cross( fdx, fdy ) );
#else
	vec3 normal = normalize( vNormal );
	#ifdef DOUBLE_SIDED
		normal *= faceDirection;
	#endif
#endif
#if defined( USE_NORMALMAP_TANGENTSPACE ) || defined( USE_CLEARCOAT_NORMALMAP ) || defined( USE_ANISOTROPY )
	#ifdef USE_TANGENT
		mat3 tbn = mat3( normalize( vTangent ), normalize( vBitangent ), normal );
	#else
		mat3 tbn = getTangentFrame( - vViewPosition, normal,
		#if defined( USE_NORMALMAP )
			vNormalMapUv
		#elif defined( USE_CLEARCOAT_NORMALMAP )
			vClearcoatNormalMapUv
		#else
			vUv
		#endif
		);
	#endif
	#if defined( DOUBLE_SIDED ) && ! defined( FLAT_SHADED )
		tbn[0] *= faceDirection;
		tbn[1] *= faceDirection;
	#endif
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	#ifdef USE_TANGENT
		mat3 tbn2 = mat3( normalize( vTangent ), normalize( vBitangent ), normal );
	#else
		mat3 tbn2 = getTangentFrame( - vViewPosition, normal, vClearcoatNormalMapUv );
	#endif
	#if defined( DOUBLE_SIDED ) && ! defined( FLAT_SHADED )
		tbn2[0] *= faceDirection;
		tbn2[1] *= faceDirection;
	#endif
#endif
vec3 nonPerturbedNormal = normal;`,P_=`#ifdef USE_NORMALMAP_OBJECTSPACE
	normal = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
	#ifdef FLIP_SIDED
		normal = - normal;
	#endif
	#ifdef DOUBLE_SIDED
		normal = normal * faceDirection;
	#endif
	normal = normalize( normalMatrix * normal );
#elif defined( USE_NORMALMAP_TANGENTSPACE )
	vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
	mapN.xy *= normalScale;
	normal = normalize( tbn * mapN );
#elif defined( USE_BUMPMAP )
	normal = perturbNormalArb( - vViewPosition, normal, dHdxy_fwd(), faceDirection );
#endif`,I_=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,D_=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,L_=`#ifndef FLAT_SHADED
	vNormal = normalize( transformedNormal );
	#ifdef USE_TANGENT
		vTangent = normalize( transformedTangent );
		vBitangent = normalize( cross( vNormal, vTangent ) * tangent.w );
	#endif
#endif`,U_=`#ifdef USE_NORMALMAP
	uniform sampler2D normalMap;
	uniform vec2 normalScale;
#endif
#ifdef USE_NORMALMAP_OBJECTSPACE
	uniform mat3 normalMatrix;
#endif
#if ! defined ( USE_TANGENT ) && ( defined ( USE_NORMALMAP_TANGENTSPACE ) || defined ( USE_CLEARCOAT_NORMALMAP ) || defined( USE_ANISOTROPY ) )
	mat3 getTangentFrame( vec3 eye_pos, vec3 surf_norm, vec2 uv ) {
		vec3 q0 = dFdx( eye_pos.xyz );
		vec3 q1 = dFdy( eye_pos.xyz );
		vec2 st0 = dFdx( uv.st );
		vec2 st1 = dFdy( uv.st );
		vec3 N = surf_norm;
		vec3 q1perp = cross( q1, N );
		vec3 q0perp = cross( N, q0 );
		vec3 T = q1perp * st0.x + q0perp * st1.x;
		vec3 B = q1perp * st0.y + q0perp * st1.y;
		float det = max( dot( T, T ), dot( B, B ) );
		float scale = ( det == 0.0 ) ? 0.0 : inversesqrt( det );
		return mat3( T * scale, B * scale, N );
	}
#endif`,N_=`#ifdef USE_CLEARCOAT
	vec3 clearcoatNormal = nonPerturbedNormal;
#endif`,O_=`#ifdef USE_CLEARCOAT_NORMALMAP
	vec3 clearcoatMapN = texture2D( clearcoatNormalMap, vClearcoatNormalMapUv ).xyz * 2.0 - 1.0;
	clearcoatMapN.xy *= clearcoatNormalScale;
	clearcoatNormal = normalize( tbn2 * clearcoatMapN );
#endif`,F_=`#ifdef USE_CLEARCOATMAP
	uniform sampler2D clearcoatMap;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	uniform sampler2D clearcoatNormalMap;
	uniform vec2 clearcoatNormalScale;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	uniform sampler2D clearcoatRoughnessMap;
#endif`,B_=`#ifdef USE_IRIDESCENCEMAP
	uniform sampler2D iridescenceMap;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	uniform sampler2D iridescenceThicknessMap;
#endif`,z_=`#ifdef OPAQUE
diffuseColor.a = 1.0;
#endif
#ifdef USE_TRANSMISSION
diffuseColor.a *= material.transmissionAlpha;
#endif
gl_FragColor = vec4( outgoingLight, diffuseColor.a );`,k_=`vec3 packNormalToRGB( const in vec3 normal ) {
	return normalize( normal ) * 0.5 + 0.5;
}
vec3 unpackRGBToNormal( const in vec3 rgb ) {
	return 2.0 * rgb.xyz - 1.0;
}
const float PackUpscale = 256. / 255.;const float UnpackDownscale = 255. / 256.;const float ShiftRight8 = 1. / 256.;
const float Inv255 = 1. / 255.;
const vec4 PackFactors = vec4( 1.0, 256.0, 256.0 * 256.0, 256.0 * 256.0 * 256.0 );
const vec2 UnpackFactors2 = vec2( UnpackDownscale, 1.0 / PackFactors.g );
const vec3 UnpackFactors3 = vec3( UnpackDownscale / PackFactors.rg, 1.0 / PackFactors.b );
const vec4 UnpackFactors4 = vec4( UnpackDownscale / PackFactors.rgb, 1.0 / PackFactors.a );
vec4 packDepthToRGBA( const in float v ) {
	if( v <= 0.0 )
		return vec4( 0., 0., 0., 0. );
	if( v >= 1.0 )
		return vec4( 1., 1., 1., 1. );
	float vuf;
	float af = modf( v * PackFactors.a, vuf );
	float bf = modf( vuf * ShiftRight8, vuf );
	float gf = modf( vuf * ShiftRight8, vuf );
	return vec4( vuf * Inv255, gf * PackUpscale, bf * PackUpscale, af );
}
vec3 packDepthToRGB( const in float v ) {
	if( v <= 0.0 )
		return vec3( 0., 0., 0. );
	if( v >= 1.0 )
		return vec3( 1., 1., 1. );
	float vuf;
	float bf = modf( v * PackFactors.b, vuf );
	float gf = modf( vuf * ShiftRight8, vuf );
	return vec3( vuf * Inv255, gf * PackUpscale, bf );
}
vec2 packDepthToRG( const in float v ) {
	if( v <= 0.0 )
		return vec2( 0., 0. );
	if( v >= 1.0 )
		return vec2( 1., 1. );
	float vuf;
	float gf = modf( v * 256., vuf );
	return vec2( vuf * Inv255, gf );
}
float unpackRGBAToDepth( const in vec4 v ) {
	return dot( v, UnpackFactors4 );
}
float unpackRGBToDepth( const in vec3 v ) {
	return dot( v, UnpackFactors3 );
}
float unpackRGToDepth( const in vec2 v ) {
	return v.r * UnpackFactors2.r + v.g * UnpackFactors2.g;
}
vec4 pack2HalfToRGBA( const in vec2 v ) {
	vec4 r = vec4( v.x, fract( v.x * 255.0 ), v.y, fract( v.y * 255.0 ) );
	return vec4( r.x - r.y / 255.0, r.y, r.z - r.w / 255.0, r.w );
}
vec2 unpackRGBATo2Half( const in vec4 v ) {
	return vec2( v.x + ( v.y / 255.0 ), v.z + ( v.w / 255.0 ) );
}
float viewZToOrthographicDepth( const in float viewZ, const in float near, const in float far ) {
	return ( viewZ + near ) / ( near - far );
}
float orthographicDepthToViewZ( const in float depth, const in float near, const in float far ) {
	return depth * ( near - far ) - near;
}
float viewZToPerspectiveDepth( const in float viewZ, const in float near, const in float far ) {
	return ( ( near + viewZ ) * far ) / ( ( far - near ) * viewZ );
}
float perspectiveDepthToViewZ( const in float depth, const in float near, const in float far ) {
	return ( near * far ) / ( ( far - near ) * depth - far );
}`,H_=`#ifdef PREMULTIPLIED_ALPHA
	gl_FragColor.rgb *= gl_FragColor.a;
#endif`,V_=`vec4 mvPosition = vec4( transformed, 1.0 );
#ifdef USE_BATCHING
	mvPosition = batchingMatrix * mvPosition;
#endif
#ifdef USE_INSTANCING
	mvPosition = instanceMatrix * mvPosition;
#endif
mvPosition = modelViewMatrix * mvPosition;
gl_Position = projectionMatrix * mvPosition;`,G_=`#ifdef DITHERING
	gl_FragColor.rgb = dithering( gl_FragColor.rgb );
#endif`,W_=`#ifdef DITHERING
	vec3 dithering( vec3 color ) {
		float grid_position = rand( gl_FragCoord.xy );
		vec3 dither_shift_RGB = vec3( 0.25 / 255.0, -0.25 / 255.0, 0.25 / 255.0 );
		dither_shift_RGB = mix( 2.0 * dither_shift_RGB, -2.0 * dither_shift_RGB, grid_position );
		return color + dither_shift_RGB;
	}
#endif`,X_=`float roughnessFactor = roughness;
#ifdef USE_ROUGHNESSMAP
	vec4 texelRoughness = texture2D( roughnessMap, vRoughnessMapUv );
	roughnessFactor *= texelRoughness.g;
#endif`,Y_=`#ifdef USE_ROUGHNESSMAP
	uniform sampler2D roughnessMap;
#endif`,q_=`#if NUM_SPOT_LIGHT_COORDS > 0
	varying vec4 vSpotLightCoord[ NUM_SPOT_LIGHT_COORDS ];
#endif
#if NUM_SPOT_LIGHT_MAPS > 0
	uniform sampler2D spotLightMap[ NUM_SPOT_LIGHT_MAPS ];
#endif
#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
		uniform sampler2D directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS ];
		varying vec4 vDirectionalShadowCoord[ NUM_DIR_LIGHT_SHADOWS ];
		struct DirectionalLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform DirectionalLightShadow directionalLightShadows[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
		uniform sampler2D spotShadowMap[ NUM_SPOT_LIGHT_SHADOWS ];
		struct SpotLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform SpotLightShadow spotLightShadows[ NUM_SPOT_LIGHT_SHADOWS ];
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		uniform sampler2D pointShadowMap[ NUM_POINT_LIGHT_SHADOWS ];
		varying vec4 vPointShadowCoord[ NUM_POINT_LIGHT_SHADOWS ];
		struct PointLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
			float shadowCameraNear;
			float shadowCameraFar;
		};
		uniform PointLightShadow pointLightShadows[ NUM_POINT_LIGHT_SHADOWS ];
	#endif
	float texture2DCompare( sampler2D depths, vec2 uv, float compare ) {
		return step( compare, unpackRGBAToDepth( texture2D( depths, uv ) ) );
	}
	vec2 texture2DDistribution( sampler2D shadow, vec2 uv ) {
		return unpackRGBATo2Half( texture2D( shadow, uv ) );
	}
	float VSMShadow (sampler2D shadow, vec2 uv, float compare ){
		float occlusion = 1.0;
		vec2 distribution = texture2DDistribution( shadow, uv );
		float hard_shadow = step( compare , distribution.x );
		if (hard_shadow != 1.0 ) {
			float distance = compare - distribution.x ;
			float variance = max( 0.00000, distribution.y * distribution.y );
			float softness_probability = variance / (variance + distance * distance );			softness_probability = clamp( ( softness_probability - 0.3 ) / ( 0.95 - 0.3 ), 0.0, 1.0 );			occlusion = clamp( max( hard_shadow, softness_probability ), 0.0, 1.0 );
		}
		return occlusion;
	}
	float getShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
		float shadow = 1.0;
		shadowCoord.xyz /= shadowCoord.w;
		shadowCoord.z += shadowBias;
		bool inFrustum = shadowCoord.x >= 0.0 && shadowCoord.x <= 1.0 && shadowCoord.y >= 0.0 && shadowCoord.y <= 1.0;
		bool frustumTest = inFrustum && shadowCoord.z <= 1.0;
		if ( frustumTest ) {
		#if defined( SHADOWMAP_TYPE_PCF )
			vec2 texelSize = vec2( 1.0 ) / shadowMapSize;
			float dx0 = - texelSize.x * shadowRadius;
			float dy0 = - texelSize.y * shadowRadius;
			float dx1 = + texelSize.x * shadowRadius;
			float dy1 = + texelSize.y * shadowRadius;
			float dx2 = dx0 / 2.0;
			float dy2 = dy0 / 2.0;
			float dx3 = dx1 / 2.0;
			float dy3 = dy1 / 2.0;
			shadow = (
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx0, dy0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx1, dy0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx2, dy2 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy2 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx3, dy2 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx0, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx2, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy, shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx3, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx1, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx2, dy3 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy3 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx3, dy3 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx0, dy1 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy1 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx1, dy1 ), shadowCoord.z )
			) * ( 1.0 / 17.0 );
		#elif defined( SHADOWMAP_TYPE_PCF_SOFT )
			vec2 texelSize = vec2( 1.0 ) / shadowMapSize;
			float dx = texelSize.x;
			float dy = texelSize.y;
			vec2 uv = shadowCoord.xy;
			vec2 f = fract( uv * shadowMapSize + 0.5 );
			uv -= f * texelSize;
			shadow = (
				texture2DCompare( shadowMap, uv, shadowCoord.z ) +
				texture2DCompare( shadowMap, uv + vec2( dx, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, uv + vec2( 0.0, dy ), shadowCoord.z ) +
				texture2DCompare( shadowMap, uv + texelSize, shadowCoord.z ) +
				mix( texture2DCompare( shadowMap, uv + vec2( -dx, 0.0 ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, 0.0 ), shadowCoord.z ),
					 f.x ) +
				mix( texture2DCompare( shadowMap, uv + vec2( -dx, dy ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, dy ), shadowCoord.z ),
					 f.x ) +
				mix( texture2DCompare( shadowMap, uv + vec2( 0.0, -dy ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( 0.0, 2.0 * dy ), shadowCoord.z ),
					 f.y ) +
				mix( texture2DCompare( shadowMap, uv + vec2( dx, -dy ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( dx, 2.0 * dy ), shadowCoord.z ),
					 f.y ) +
				mix( mix( texture2DCompare( shadowMap, uv + vec2( -dx, -dy ), shadowCoord.z ),
						  texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, -dy ), shadowCoord.z ),
						  f.x ),
					 mix( texture2DCompare( shadowMap, uv + vec2( -dx, 2.0 * dy ), shadowCoord.z ),
						  texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, 2.0 * dy ), shadowCoord.z ),
						  f.x ),
					 f.y )
			) * ( 1.0 / 9.0 );
		#elif defined( SHADOWMAP_TYPE_VSM )
			shadow = VSMShadow( shadowMap, shadowCoord.xy, shadowCoord.z );
		#else
			shadow = texture2DCompare( shadowMap, shadowCoord.xy, shadowCoord.z );
		#endif
		}
		return mix( 1.0, shadow, shadowIntensity );
	}
	vec2 cubeToUV( vec3 v, float texelSizeY ) {
		vec3 absV = abs( v );
		float scaleToCube = 1.0 / max( absV.x, max( absV.y, absV.z ) );
		absV *= scaleToCube;
		v *= scaleToCube * ( 1.0 - 2.0 * texelSizeY );
		vec2 planar = v.xy;
		float almostATexel = 1.5 * texelSizeY;
		float almostOne = 1.0 - almostATexel;
		if ( absV.z >= almostOne ) {
			if ( v.z > 0.0 )
				planar.x = 4.0 - v.x;
		} else if ( absV.x >= almostOne ) {
			float signX = sign( v.x );
			planar.x = v.z * signX + 2.0 * signX;
		} else if ( absV.y >= almostOne ) {
			float signY = sign( v.y );
			planar.x = v.x + 2.0 * signY + 2.0;
			planar.y = v.z * signY - 2.0;
		}
		return vec2( 0.125, 0.25 ) * planar + vec2( 0.375, 0.75 );
	}
	float getPointShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord, float shadowCameraNear, float shadowCameraFar ) {
		float shadow = 1.0;
		vec3 lightToPosition = shadowCoord.xyz;
		
		float lightToPositionLength = length( lightToPosition );
		if ( lightToPositionLength - shadowCameraFar <= 0.0 && lightToPositionLength - shadowCameraNear >= 0.0 ) {
			float dp = ( lightToPositionLength - shadowCameraNear ) / ( shadowCameraFar - shadowCameraNear );			dp += shadowBias;
			vec3 bd3D = normalize( lightToPosition );
			vec2 texelSize = vec2( 1.0 ) / ( shadowMapSize * vec2( 4.0, 2.0 ) );
			#if defined( SHADOWMAP_TYPE_PCF ) || defined( SHADOWMAP_TYPE_PCF_SOFT ) || defined( SHADOWMAP_TYPE_VSM )
				vec2 offset = vec2( - 1, 1 ) * shadowRadius * texelSize.y;
				shadow = (
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xyy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yyy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xyx, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yyx, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xxy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yxy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xxx, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yxx, texelSize.y ), dp )
				) * ( 1.0 / 9.0 );
			#else
				shadow = texture2DCompare( shadowMap, cubeToUV( bd3D, texelSize.y ), dp );
			#endif
		}
		return mix( 1.0, shadow, shadowIntensity );
	}
#endif`,Z_=`#if NUM_SPOT_LIGHT_COORDS > 0
	uniform mat4 spotLightMatrix[ NUM_SPOT_LIGHT_COORDS ];
	varying vec4 vSpotLightCoord[ NUM_SPOT_LIGHT_COORDS ];
#endif
#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
		uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
		varying vec4 vDirectionalShadowCoord[ NUM_DIR_LIGHT_SHADOWS ];
		struct DirectionalLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform DirectionalLightShadow directionalLightShadows[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
		struct SpotLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform SpotLightShadow spotLightShadows[ NUM_SPOT_LIGHT_SHADOWS ];
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		uniform mat4 pointShadowMatrix[ NUM_POINT_LIGHT_SHADOWS ];
		varying vec4 vPointShadowCoord[ NUM_POINT_LIGHT_SHADOWS ];
		struct PointLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
			float shadowCameraNear;
			float shadowCameraFar;
		};
		uniform PointLightShadow pointLightShadows[ NUM_POINT_LIGHT_SHADOWS ];
	#endif
#endif`,J_=`#if ( defined( USE_SHADOWMAP ) && ( NUM_DIR_LIGHT_SHADOWS > 0 || NUM_POINT_LIGHT_SHADOWS > 0 ) ) || ( NUM_SPOT_LIGHT_COORDS > 0 )
	vec3 shadowWorldNormal = inverseTransformDirection( transformedNormal, viewMatrix );
	vec4 shadowWorldPosition;
#endif
#if defined( USE_SHADOWMAP )
	#if NUM_DIR_LIGHT_SHADOWS > 0
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_DIR_LIGHT_SHADOWS; i ++ ) {
			shadowWorldPosition = worldPosition + vec4( shadowWorldNormal * directionalLightShadows[ i ].shadowNormalBias, 0 );
			vDirectionalShadowCoord[ i ] = directionalShadowMatrix[ i ] * shadowWorldPosition;
		}
		#pragma unroll_loop_end
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_POINT_LIGHT_SHADOWS; i ++ ) {
			shadowWorldPosition = worldPosition + vec4( shadowWorldNormal * pointLightShadows[ i ].shadowNormalBias, 0 );
			vPointShadowCoord[ i ] = pointShadowMatrix[ i ] * shadowWorldPosition;
		}
		#pragma unroll_loop_end
	#endif
#endif
#if NUM_SPOT_LIGHT_COORDS > 0
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHT_COORDS; i ++ ) {
		shadowWorldPosition = worldPosition;
		#if ( defined( USE_SHADOWMAP ) && UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
			shadowWorldPosition.xyz += shadowWorldNormal * spotLightShadows[ i ].shadowNormalBias;
		#endif
		vSpotLightCoord[ i ] = spotLightMatrix[ i ] * shadowWorldPosition;
	}
	#pragma unroll_loop_end
#endif`,K_=`float getShadowMask() {
	float shadow = 1.0;
	#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
	DirectionalLightShadow directionalLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_DIR_LIGHT_SHADOWS; i ++ ) {
		directionalLight = directionalLightShadows[ i ];
		shadow *= receiveShadow ? getShadow( directionalShadowMap[ i ], directionalLight.shadowMapSize, directionalLight.shadowIntensity, directionalLight.shadowBias, directionalLight.shadowRadius, vDirectionalShadowCoord[ i ] ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
	SpotLightShadow spotLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHT_SHADOWS; i ++ ) {
		spotLight = spotLightShadows[ i ];
		shadow *= receiveShadow ? getShadow( spotShadowMap[ i ], spotLight.shadowMapSize, spotLight.shadowIntensity, spotLight.shadowBias, spotLight.shadowRadius, vSpotLightCoord[ i ] ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
	PointLightShadow pointLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_POINT_LIGHT_SHADOWS; i ++ ) {
		pointLight = pointLightShadows[ i ];
		shadow *= receiveShadow ? getPointShadow( pointShadowMap[ i ], pointLight.shadowMapSize, pointLight.shadowIntensity, pointLight.shadowBias, pointLight.shadowRadius, vPointShadowCoord[ i ], pointLight.shadowCameraNear, pointLight.shadowCameraFar ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#endif
	return shadow;
}`,j_=`#ifdef USE_SKINNING
	mat4 boneMatX = getBoneMatrix( skinIndex.x );
	mat4 boneMatY = getBoneMatrix( skinIndex.y );
	mat4 boneMatZ = getBoneMatrix( skinIndex.z );
	mat4 boneMatW = getBoneMatrix( skinIndex.w );
#endif`,Q_=`#ifdef USE_SKINNING
	uniform mat4 bindMatrix;
	uniform mat4 bindMatrixInverse;
	uniform highp sampler2D boneTexture;
	mat4 getBoneMatrix( const in float i ) {
		int size = textureSize( boneTexture, 0 ).x;
		int j = int( i ) * 4;
		int x = j % size;
		int y = j / size;
		vec4 v1 = texelFetch( boneTexture, ivec2( x, y ), 0 );
		vec4 v2 = texelFetch( boneTexture, ivec2( x + 1, y ), 0 );
		vec4 v3 = texelFetch( boneTexture, ivec2( x + 2, y ), 0 );
		vec4 v4 = texelFetch( boneTexture, ivec2( x + 3, y ), 0 );
		return mat4( v1, v2, v3, v4 );
	}
#endif`,$_=`#ifdef USE_SKINNING
	vec4 skinVertex = bindMatrix * vec4( transformed, 1.0 );
	vec4 skinned = vec4( 0.0 );
	skinned += boneMatX * skinVertex * skinWeight.x;
	skinned += boneMatY * skinVertex * skinWeight.y;
	skinned += boneMatZ * skinVertex * skinWeight.z;
	skinned += boneMatW * skinVertex * skinWeight.w;
	transformed = ( bindMatrixInverse * skinned ).xyz;
#endif`,t1=`#ifdef USE_SKINNING
	mat4 skinMatrix = mat4( 0.0 );
	skinMatrix += skinWeight.x * boneMatX;
	skinMatrix += skinWeight.y * boneMatY;
	skinMatrix += skinWeight.z * boneMatZ;
	skinMatrix += skinWeight.w * boneMatW;
	skinMatrix = bindMatrixInverse * skinMatrix * bindMatrix;
	objectNormal = vec4( skinMatrix * vec4( objectNormal, 0.0 ) ).xyz;
	#ifdef USE_TANGENT
		objectTangent = vec4( skinMatrix * vec4( objectTangent, 0.0 ) ).xyz;
	#endif
#endif`,e1=`float specularStrength;
#ifdef USE_SPECULARMAP
	vec4 texelSpecular = texture2D( specularMap, vSpecularMapUv );
	specularStrength = texelSpecular.r;
#else
	specularStrength = 1.0;
#endif`,n1=`#ifdef USE_SPECULARMAP
	uniform sampler2D specularMap;
#endif`,i1=`#if defined( TONE_MAPPING )
	gl_FragColor.rgb = toneMapping( gl_FragColor.rgb );
#endif`,s1=`#ifndef saturate
#define saturate( a ) clamp( a, 0.0, 1.0 )
#endif
uniform float toneMappingExposure;
vec3 LinearToneMapping( vec3 color ) {
	return saturate( toneMappingExposure * color );
}
vec3 ReinhardToneMapping( vec3 color ) {
	color *= toneMappingExposure;
	return saturate( color / ( vec3( 1.0 ) + color ) );
}
vec3 CineonToneMapping( vec3 color ) {
	color *= toneMappingExposure;
	color = max( vec3( 0.0 ), color - 0.004 );
	return pow( ( color * ( 6.2 * color + 0.5 ) ) / ( color * ( 6.2 * color + 1.7 ) + 0.06 ), vec3( 2.2 ) );
}
vec3 RRTAndODTFit( vec3 v ) {
	vec3 a = v * ( v + 0.0245786 ) - 0.000090537;
	vec3 b = v * ( 0.983729 * v + 0.4329510 ) + 0.238081;
	return a / b;
}
vec3 ACESFilmicToneMapping( vec3 color ) {
	const mat3 ACESInputMat = mat3(
		vec3( 0.59719, 0.07600, 0.02840 ),		vec3( 0.35458, 0.90834, 0.13383 ),
		vec3( 0.04823, 0.01566, 0.83777 )
	);
	const mat3 ACESOutputMat = mat3(
		vec3(  1.60475, -0.10208, -0.00327 ),		vec3( -0.53108,  1.10813, -0.07276 ),
		vec3( -0.07367, -0.00605,  1.07602 )
	);
	color *= toneMappingExposure / 0.6;
	color = ACESInputMat * color;
	color = RRTAndODTFit( color );
	color = ACESOutputMat * color;
	return saturate( color );
}
const mat3 LINEAR_REC2020_TO_LINEAR_SRGB = mat3(
	vec3( 1.6605, - 0.1246, - 0.0182 ),
	vec3( - 0.5876, 1.1329, - 0.1006 ),
	vec3( - 0.0728, - 0.0083, 1.1187 )
);
const mat3 LINEAR_SRGB_TO_LINEAR_REC2020 = mat3(
	vec3( 0.6274, 0.0691, 0.0164 ),
	vec3( 0.3293, 0.9195, 0.0880 ),
	vec3( 0.0433, 0.0113, 0.8956 )
);
vec3 agxDefaultContrastApprox( vec3 x ) {
	vec3 x2 = x * x;
	vec3 x4 = x2 * x2;
	return + 15.5 * x4 * x2
		- 40.14 * x4 * x
		+ 31.96 * x4
		- 6.868 * x2 * x
		+ 0.4298 * x2
		+ 0.1191 * x
		- 0.00232;
}
vec3 AgXToneMapping( vec3 color ) {
	const mat3 AgXInsetMatrix = mat3(
		vec3( 0.856627153315983, 0.137318972929847, 0.11189821299995 ),
		vec3( 0.0951212405381588, 0.761241990602591, 0.0767994186031903 ),
		vec3( 0.0482516061458583, 0.101439036467562, 0.811302368396859 )
	);
	const mat3 AgXOutsetMatrix = mat3(
		vec3( 1.1271005818144368, - 0.1413297634984383, - 0.14132976349843826 ),
		vec3( - 0.11060664309660323, 1.157823702216272, - 0.11060664309660294 ),
		vec3( - 0.016493938717834573, - 0.016493938717834257, 1.2519364065950405 )
	);
	const float AgxMinEv = - 12.47393;	const float AgxMaxEv = 4.026069;
	color *= toneMappingExposure;
	color = LINEAR_SRGB_TO_LINEAR_REC2020 * color;
	color = AgXInsetMatrix * color;
	color = max( color, 1e-10 );	color = log2( color );
	color = ( color - AgxMinEv ) / ( AgxMaxEv - AgxMinEv );
	color = clamp( color, 0.0, 1.0 );
	color = agxDefaultContrastApprox( color );
	color = AgXOutsetMatrix * color;
	color = pow( max( vec3( 0.0 ), color ), vec3( 2.2 ) );
	color = LINEAR_REC2020_TO_LINEAR_SRGB * color;
	color = clamp( color, 0.0, 1.0 );
	return color;
}
vec3 NeutralToneMapping( vec3 color ) {
	const float StartCompression = 0.8 - 0.04;
	const float Desaturation = 0.15;
	color *= toneMappingExposure;
	float x = min( color.r, min( color.g, color.b ) );
	float offset = x < 0.08 ? x - 6.25 * x * x : 0.04;
	color -= offset;
	float peak = max( color.r, max( color.g, color.b ) );
	if ( peak < StartCompression ) return color;
	float d = 1. - StartCompression;
	float newPeak = 1. - d * d / ( peak + d - StartCompression );
	color *= newPeak / peak;
	float g = 1. - 1. / ( Desaturation * ( peak - newPeak ) + 1. );
	return mix( color, vec3( newPeak ), g );
}
vec3 CustomToneMapping( vec3 color ) { return color; }`,r1=`#ifdef USE_TRANSMISSION
	material.transmission = transmission;
	material.transmissionAlpha = 1.0;
	material.thickness = thickness;
	material.attenuationDistance = attenuationDistance;
	material.attenuationColor = attenuationColor;
	#ifdef USE_TRANSMISSIONMAP
		material.transmission *= texture2D( transmissionMap, vTransmissionMapUv ).r;
	#endif
	#ifdef USE_THICKNESSMAP
		material.thickness *= texture2D( thicknessMap, vThicknessMapUv ).g;
	#endif
	vec3 pos = vWorldPosition;
	vec3 v = normalize( cameraPosition - pos );
	vec3 n = inverseTransformDirection( normal, viewMatrix );
	vec4 transmitted = getIBLVolumeRefraction(
		n, v, material.roughness, material.diffuseColor, material.specularColor, material.specularF90,
		pos, modelMatrix, viewMatrix, projectionMatrix, material.dispersion, material.ior, material.thickness,
		material.attenuationColor, material.attenuationDistance );
	material.transmissionAlpha = mix( material.transmissionAlpha, transmitted.a, material.transmission );
	totalDiffuse = mix( totalDiffuse, transmitted.rgb, material.transmission );
#endif`,o1=`#ifdef USE_TRANSMISSION
	uniform float transmission;
	uniform float thickness;
	uniform float attenuationDistance;
	uniform vec3 attenuationColor;
	#ifdef USE_TRANSMISSIONMAP
		uniform sampler2D transmissionMap;
	#endif
	#ifdef USE_THICKNESSMAP
		uniform sampler2D thicknessMap;
	#endif
	uniform vec2 transmissionSamplerSize;
	uniform sampler2D transmissionSamplerMap;
	uniform mat4 modelMatrix;
	uniform mat4 projectionMatrix;
	varying vec3 vWorldPosition;
	float w0( float a ) {
		return ( 1.0 / 6.0 ) * ( a * ( a * ( - a + 3.0 ) - 3.0 ) + 1.0 );
	}
	float w1( float a ) {
		return ( 1.0 / 6.0 ) * ( a *  a * ( 3.0 * a - 6.0 ) + 4.0 );
	}
	float w2( float a ){
		return ( 1.0 / 6.0 ) * ( a * ( a * ( - 3.0 * a + 3.0 ) + 3.0 ) + 1.0 );
	}
	float w3( float a ) {
		return ( 1.0 / 6.0 ) * ( a * a * a );
	}
	float g0( float a ) {
		return w0( a ) + w1( a );
	}
	float g1( float a ) {
		return w2( a ) + w3( a );
	}
	float h0( float a ) {
		return - 1.0 + w1( a ) / ( w0( a ) + w1( a ) );
	}
	float h1( float a ) {
		return 1.0 + w3( a ) / ( w2( a ) + w3( a ) );
	}
	vec4 bicubic( sampler2D tex, vec2 uv, vec4 texelSize, float lod ) {
		uv = uv * texelSize.zw + 0.5;
		vec2 iuv = floor( uv );
		vec2 fuv = fract( uv );
		float g0x = g0( fuv.x );
		float g1x = g1( fuv.x );
		float h0x = h0( fuv.x );
		float h1x = h1( fuv.x );
		float h0y = h0( fuv.y );
		float h1y = h1( fuv.y );
		vec2 p0 = ( vec2( iuv.x + h0x, iuv.y + h0y ) - 0.5 ) * texelSize.xy;
		vec2 p1 = ( vec2( iuv.x + h1x, iuv.y + h0y ) - 0.5 ) * texelSize.xy;
		vec2 p2 = ( vec2( iuv.x + h0x, iuv.y + h1y ) - 0.5 ) * texelSize.xy;
		vec2 p3 = ( vec2( iuv.x + h1x, iuv.y + h1y ) - 0.5 ) * texelSize.xy;
		return g0( fuv.y ) * ( g0x * textureLod( tex, p0, lod ) + g1x * textureLod( tex, p1, lod ) ) +
			g1( fuv.y ) * ( g0x * textureLod( tex, p2, lod ) + g1x * textureLod( tex, p3, lod ) );
	}
	vec4 textureBicubic( sampler2D sampler, vec2 uv, float lod ) {
		vec2 fLodSize = vec2( textureSize( sampler, int( lod ) ) );
		vec2 cLodSize = vec2( textureSize( sampler, int( lod + 1.0 ) ) );
		vec2 fLodSizeInv = 1.0 / fLodSize;
		vec2 cLodSizeInv = 1.0 / cLodSize;
		vec4 fSample = bicubic( sampler, uv, vec4( fLodSizeInv, fLodSize ), floor( lod ) );
		vec4 cSample = bicubic( sampler, uv, vec4( cLodSizeInv, cLodSize ), ceil( lod ) );
		return mix( fSample, cSample, fract( lod ) );
	}
	vec3 getVolumeTransmissionRay( const in vec3 n, const in vec3 v, const in float thickness, const in float ior, const in mat4 modelMatrix ) {
		vec3 refractionVector = refract( - v, normalize( n ), 1.0 / ior );
		vec3 modelScale;
		modelScale.x = length( vec3( modelMatrix[ 0 ].xyz ) );
		modelScale.y = length( vec3( modelMatrix[ 1 ].xyz ) );
		modelScale.z = length( vec3( modelMatrix[ 2 ].xyz ) );
		return normalize( refractionVector ) * thickness * modelScale;
	}
	float applyIorToRoughness( const in float roughness, const in float ior ) {
		return roughness * clamp( ior * 2.0 - 2.0, 0.0, 1.0 );
	}
	vec4 getTransmissionSample( const in vec2 fragCoord, const in float roughness, const in float ior ) {
		float lod = log2( transmissionSamplerSize.x ) * applyIorToRoughness( roughness, ior );
		return textureBicubic( transmissionSamplerMap, fragCoord.xy, lod );
	}
	vec3 volumeAttenuation( const in float transmissionDistance, const in vec3 attenuationColor, const in float attenuationDistance ) {
		if ( isinf( attenuationDistance ) ) {
			return vec3( 1.0 );
		} else {
			vec3 attenuationCoefficient = -log( attenuationColor ) / attenuationDistance;
			vec3 transmittance = exp( - attenuationCoefficient * transmissionDistance );			return transmittance;
		}
	}
	vec4 getIBLVolumeRefraction( const in vec3 n, const in vec3 v, const in float roughness, const in vec3 diffuseColor,
		const in vec3 specularColor, const in float specularF90, const in vec3 position, const in mat4 modelMatrix,
		const in mat4 viewMatrix, const in mat4 projMatrix, const in float dispersion, const in float ior, const in float thickness,
		const in vec3 attenuationColor, const in float attenuationDistance ) {
		vec4 transmittedLight;
		vec3 transmittance;
		#ifdef USE_DISPERSION
			float halfSpread = ( ior - 1.0 ) * 0.025 * dispersion;
			vec3 iors = vec3( ior - halfSpread, ior, ior + halfSpread );
			for ( int i = 0; i < 3; i ++ ) {
				vec3 transmissionRay = getVolumeTransmissionRay( n, v, thickness, iors[ i ], modelMatrix );
				vec3 refractedRayExit = position + transmissionRay;
		
				vec4 ndcPos = projMatrix * viewMatrix * vec4( refractedRayExit, 1.0 );
				vec2 refractionCoords = ndcPos.xy / ndcPos.w;
				refractionCoords += 1.0;
				refractionCoords /= 2.0;
		
				vec4 transmissionSample = getTransmissionSample( refractionCoords, roughness, iors[ i ] );
				transmittedLight[ i ] = transmissionSample[ i ];
				transmittedLight.a += transmissionSample.a;
				transmittance[ i ] = diffuseColor[ i ] * volumeAttenuation( length( transmissionRay ), attenuationColor, attenuationDistance )[ i ];
			}
			transmittedLight.a /= 3.0;
		
		#else
		
			vec3 transmissionRay = getVolumeTransmissionRay( n, v, thickness, ior, modelMatrix );
			vec3 refractedRayExit = position + transmissionRay;
			vec4 ndcPos = projMatrix * viewMatrix * vec4( refractedRayExit, 1.0 );
			vec2 refractionCoords = ndcPos.xy / ndcPos.w;
			refractionCoords += 1.0;
			refractionCoords /= 2.0;
			transmittedLight = getTransmissionSample( refractionCoords, roughness, ior );
			transmittance = diffuseColor * volumeAttenuation( length( transmissionRay ), attenuationColor, attenuationDistance );
		
		#endif
		vec3 attenuatedColor = transmittance * transmittedLight.rgb;
		vec3 F = EnvironmentBRDF( n, v, specularColor, specularF90, roughness );
		float transmittanceFactor = ( transmittance.r + transmittance.g + transmittance.b ) / 3.0;
		return vec4( ( 1.0 - F ) * attenuatedColor, 1.0 - ( 1.0 - transmittedLight.a ) * transmittanceFactor );
	}
#endif`,a1=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	varying vec2 vUv;
#endif
#ifdef USE_MAP
	varying vec2 vMapUv;
#endif
#ifdef USE_ALPHAMAP
	varying vec2 vAlphaMapUv;
#endif
#ifdef USE_LIGHTMAP
	varying vec2 vLightMapUv;
#endif
#ifdef USE_AOMAP
	varying vec2 vAoMapUv;
#endif
#ifdef USE_BUMPMAP
	varying vec2 vBumpMapUv;
#endif
#ifdef USE_NORMALMAP
	varying vec2 vNormalMapUv;
#endif
#ifdef USE_EMISSIVEMAP
	varying vec2 vEmissiveMapUv;
#endif
#ifdef USE_METALNESSMAP
	varying vec2 vMetalnessMapUv;
#endif
#ifdef USE_ROUGHNESSMAP
	varying vec2 vRoughnessMapUv;
#endif
#ifdef USE_ANISOTROPYMAP
	varying vec2 vAnisotropyMapUv;
#endif
#ifdef USE_CLEARCOATMAP
	varying vec2 vClearcoatMapUv;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	varying vec2 vClearcoatNormalMapUv;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	varying vec2 vClearcoatRoughnessMapUv;
#endif
#ifdef USE_IRIDESCENCEMAP
	varying vec2 vIridescenceMapUv;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	varying vec2 vIridescenceThicknessMapUv;
#endif
#ifdef USE_SHEEN_COLORMAP
	varying vec2 vSheenColorMapUv;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	varying vec2 vSheenRoughnessMapUv;
#endif
#ifdef USE_SPECULARMAP
	varying vec2 vSpecularMapUv;
#endif
#ifdef USE_SPECULAR_COLORMAP
	varying vec2 vSpecularColorMapUv;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	varying vec2 vSpecularIntensityMapUv;
#endif
#ifdef USE_TRANSMISSIONMAP
	uniform mat3 transmissionMapTransform;
	varying vec2 vTransmissionMapUv;
#endif
#ifdef USE_THICKNESSMAP
	uniform mat3 thicknessMapTransform;
	varying vec2 vThicknessMapUv;
#endif`,l1=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	varying vec2 vUv;
#endif
#ifdef USE_MAP
	uniform mat3 mapTransform;
	varying vec2 vMapUv;
#endif
#ifdef USE_ALPHAMAP
	uniform mat3 alphaMapTransform;
	varying vec2 vAlphaMapUv;
#endif
#ifdef USE_LIGHTMAP
	uniform mat3 lightMapTransform;
	varying vec2 vLightMapUv;
#endif
#ifdef USE_AOMAP
	uniform mat3 aoMapTransform;
	varying vec2 vAoMapUv;
#endif
#ifdef USE_BUMPMAP
	uniform mat3 bumpMapTransform;
	varying vec2 vBumpMapUv;
#endif
#ifdef USE_NORMALMAP
	uniform mat3 normalMapTransform;
	varying vec2 vNormalMapUv;
#endif
#ifdef USE_DISPLACEMENTMAP
	uniform mat3 displacementMapTransform;
	varying vec2 vDisplacementMapUv;
#endif
#ifdef USE_EMISSIVEMAP
	uniform mat3 emissiveMapTransform;
	varying vec2 vEmissiveMapUv;
#endif
#ifdef USE_METALNESSMAP
	uniform mat3 metalnessMapTransform;
	varying vec2 vMetalnessMapUv;
#endif
#ifdef USE_ROUGHNESSMAP
	uniform mat3 roughnessMapTransform;
	varying vec2 vRoughnessMapUv;
#endif
#ifdef USE_ANISOTROPYMAP
	uniform mat3 anisotropyMapTransform;
	varying vec2 vAnisotropyMapUv;
#endif
#ifdef USE_CLEARCOATMAP
	uniform mat3 clearcoatMapTransform;
	varying vec2 vClearcoatMapUv;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	uniform mat3 clearcoatNormalMapTransform;
	varying vec2 vClearcoatNormalMapUv;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	uniform mat3 clearcoatRoughnessMapTransform;
	varying vec2 vClearcoatRoughnessMapUv;
#endif
#ifdef USE_SHEEN_COLORMAP
	uniform mat3 sheenColorMapTransform;
	varying vec2 vSheenColorMapUv;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	uniform mat3 sheenRoughnessMapTransform;
	varying vec2 vSheenRoughnessMapUv;
#endif
#ifdef USE_IRIDESCENCEMAP
	uniform mat3 iridescenceMapTransform;
	varying vec2 vIridescenceMapUv;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	uniform mat3 iridescenceThicknessMapTransform;
	varying vec2 vIridescenceThicknessMapUv;
#endif
#ifdef USE_SPECULARMAP
	uniform mat3 specularMapTransform;
	varying vec2 vSpecularMapUv;
#endif
#ifdef USE_SPECULAR_COLORMAP
	uniform mat3 specularColorMapTransform;
	varying vec2 vSpecularColorMapUv;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	uniform mat3 specularIntensityMapTransform;
	varying vec2 vSpecularIntensityMapUv;
#endif
#ifdef USE_TRANSMISSIONMAP
	uniform mat3 transmissionMapTransform;
	varying vec2 vTransmissionMapUv;
#endif
#ifdef USE_THICKNESSMAP
	uniform mat3 thicknessMapTransform;
	varying vec2 vThicknessMapUv;
#endif`,c1=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	vUv = vec3( uv, 1 ).xy;
#endif
#ifdef USE_MAP
	vMapUv = ( mapTransform * vec3( MAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ALPHAMAP
	vAlphaMapUv = ( alphaMapTransform * vec3( ALPHAMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_LIGHTMAP
	vLightMapUv = ( lightMapTransform * vec3( LIGHTMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_AOMAP
	vAoMapUv = ( aoMapTransform * vec3( AOMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_BUMPMAP
	vBumpMapUv = ( bumpMapTransform * vec3( BUMPMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_NORMALMAP
	vNormalMapUv = ( normalMapTransform * vec3( NORMALMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_DISPLACEMENTMAP
	vDisplacementMapUv = ( displacementMapTransform * vec3( DISPLACEMENTMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_EMISSIVEMAP
	vEmissiveMapUv = ( emissiveMapTransform * vec3( EMISSIVEMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_METALNESSMAP
	vMetalnessMapUv = ( metalnessMapTransform * vec3( METALNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ROUGHNESSMAP
	vRoughnessMapUv = ( roughnessMapTransform * vec3( ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ANISOTROPYMAP
	vAnisotropyMapUv = ( anisotropyMapTransform * vec3( ANISOTROPYMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOATMAP
	vClearcoatMapUv = ( clearcoatMapTransform * vec3( CLEARCOATMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	vClearcoatNormalMapUv = ( clearcoatNormalMapTransform * vec3( CLEARCOAT_NORMALMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	vClearcoatRoughnessMapUv = ( clearcoatRoughnessMapTransform * vec3( CLEARCOAT_ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_IRIDESCENCEMAP
	vIridescenceMapUv = ( iridescenceMapTransform * vec3( IRIDESCENCEMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	vIridescenceThicknessMapUv = ( iridescenceThicknessMapTransform * vec3( IRIDESCENCE_THICKNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SHEEN_COLORMAP
	vSheenColorMapUv = ( sheenColorMapTransform * vec3( SHEEN_COLORMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	vSheenRoughnessMapUv = ( sheenRoughnessMapTransform * vec3( SHEEN_ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULARMAP
	vSpecularMapUv = ( specularMapTransform * vec3( SPECULARMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULAR_COLORMAP
	vSpecularColorMapUv = ( specularColorMapTransform * vec3( SPECULAR_COLORMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	vSpecularIntensityMapUv = ( specularIntensityMapTransform * vec3( SPECULAR_INTENSITYMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_TRANSMISSIONMAP
	vTransmissionMapUv = ( transmissionMapTransform * vec3( TRANSMISSIONMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_THICKNESSMAP
	vThicknessMapUv = ( thicknessMapTransform * vec3( THICKNESSMAP_UV, 1 ) ).xy;
#endif`,h1=`#if defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0
	vec4 worldPosition = vec4( transformed, 1.0 );
	#ifdef USE_BATCHING
		worldPosition = batchingMatrix * worldPosition;
	#endif
	#ifdef USE_INSTANCING
		worldPosition = instanceMatrix * worldPosition;
	#endif
	worldPosition = modelMatrix * worldPosition;
#endif`,u1=`varying vec2 vUv;
uniform mat3 uvTransform;
void main() {
	vUv = ( uvTransform * vec3( uv, 1 ) ).xy;
	gl_Position = vec4( position.xy, 1.0, 1.0 );
}`,d1=`uniform sampler2D t2D;
uniform float backgroundIntensity;
varying vec2 vUv;
void main() {
	vec4 texColor = texture2D( t2D, vUv );
	#ifdef DECODE_VIDEO_TEXTURE
		texColor = vec4( mix( pow( texColor.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), texColor.rgb * 0.0773993808, vec3( lessThanEqual( texColor.rgb, vec3( 0.04045 ) ) ) ), texColor.w );
	#endif
	texColor.rgb *= backgroundIntensity;
	gl_FragColor = texColor;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,f1=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,p1=`#ifdef ENVMAP_TYPE_CUBE
	uniform samplerCube envMap;
#elif defined( ENVMAP_TYPE_CUBE_UV )
	uniform sampler2D envMap;
#endif
uniform float flipEnvMap;
uniform float backgroundBlurriness;
uniform float backgroundIntensity;
uniform mat3 backgroundRotation;
varying vec3 vWorldDirection;
#include <cube_uv_reflection_fragment>
void main() {
	#ifdef ENVMAP_TYPE_CUBE
		vec4 texColor = textureCube( envMap, backgroundRotation * vec3( flipEnvMap * vWorldDirection.x, vWorldDirection.yz ) );
	#elif defined( ENVMAP_TYPE_CUBE_UV )
		vec4 texColor = textureCubeUV( envMap, backgroundRotation * vWorldDirection, backgroundBlurriness );
	#else
		vec4 texColor = vec4( 0.0, 0.0, 0.0, 1.0 );
	#endif
	texColor.rgb *= backgroundIntensity;
	gl_FragColor = texColor;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,m1=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,g1=`uniform samplerCube tCube;
uniform float tFlip;
uniform float opacity;
varying vec3 vWorldDirection;
void main() {
	vec4 texColor = textureCube( tCube, vec3( tFlip * vWorldDirection.x, vWorldDirection.yz ) );
	gl_FragColor = texColor;
	gl_FragColor.a *= opacity;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,x1=`#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
varying vec2 vHighPrecisionZW;
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <skinbase_vertex>
	#include <morphinstance_vertex>
	#ifdef USE_DISPLACEMENTMAP
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vHighPrecisionZW = gl_Position.zw;
}`,v1=`#if DEPTH_PACKING == 3200
	uniform float opacity;
#endif
#include <common>
#include <packing>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
varying vec2 vHighPrecisionZW;
void main() {
	vec4 diffuseColor = vec4( 1.0 );
	#include <clipping_planes_fragment>
	#if DEPTH_PACKING == 3200
		diffuseColor.a = opacity;
	#endif
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <logdepthbuf_fragment>
	float fragCoordZ = 0.5 * vHighPrecisionZW[0] / vHighPrecisionZW[1] + 0.5;
	#if DEPTH_PACKING == 3200
		gl_FragColor = vec4( vec3( 1.0 - fragCoordZ ), opacity );
	#elif DEPTH_PACKING == 3201
		gl_FragColor = packDepthToRGBA( fragCoordZ );
	#elif DEPTH_PACKING == 3202
		gl_FragColor = vec4( packDepthToRGB( fragCoordZ ), 1.0 );
	#elif DEPTH_PACKING == 3203
		gl_FragColor = vec4( packDepthToRG( fragCoordZ ), 0.0, 1.0 );
	#endif
}`,_1=`#define DISTANCE
varying vec3 vWorldPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <skinbase_vertex>
	#include <morphinstance_vertex>
	#ifdef USE_DISPLACEMENTMAP
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <worldpos_vertex>
	#include <clipping_planes_vertex>
	vWorldPosition = worldPosition.xyz;
}`,y1=`#define DISTANCE
uniform vec3 referencePosition;
uniform float nearDistance;
uniform float farDistance;
varying vec3 vWorldPosition;
#include <common>
#include <packing>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <clipping_planes_pars_fragment>
void main () {
	vec4 diffuseColor = vec4( 1.0 );
	#include <clipping_planes_fragment>
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	float dist = length( vWorldPosition - referencePosition );
	dist = ( dist - nearDistance ) / ( farDistance - nearDistance );
	dist = saturate( dist );
	gl_FragColor = packDepthToRGBA( dist );
}`,M1=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
}`,b1=`uniform sampler2D tEquirect;
varying vec3 vWorldDirection;
#include <common>
void main() {
	vec3 direction = normalize( vWorldDirection );
	vec2 sampleUV = equirectUv( direction );
	gl_FragColor = texture2D( tEquirect, sampleUV );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,S1=`uniform float scale;
attribute float lineDistance;
varying float vLineDistance;
#include <common>
#include <uv_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	vLineDistance = scale * lineDistance;
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
}`,E1=`uniform vec3 diffuse;
uniform float opacity;
uniform float dashSize;
uniform float totalSize;
varying float vLineDistance;
#include <common>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	if ( mod( vLineDistance, totalSize ) > dashSize ) {
		discard;
	}
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
}`,T1=`#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#if defined ( USE_ENVMAP ) || defined ( USE_SKINNING )
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinbase_vertex>
		#include <skinnormal_vertex>
		#include <defaultnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <fog_vertex>
}`,w1=`uniform vec3 diffuse;
uniform float opacity;
#ifndef FLAT_SHADED
	varying vec3 vNormal;
#endif
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <fog_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	#ifdef USE_LIGHTMAP
		vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );
		reflectedLight.indirectDiffuse += lightMapTexel.rgb * lightMapIntensity * RECIPROCAL_PI;
	#else
		reflectedLight.indirectDiffuse += vec3( 1.0 );
	#endif
	#include <aomap_fragment>
	reflectedLight.indirectDiffuse *= diffuseColor.rgb;
	vec3 outgoingLight = reflectedLight.indirectDiffuse;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,A1=`#define LAMBERT
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,R1=`#define LAMBERT
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float opacity;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_lambert_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_lambert_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,C1=`#define MATCAP
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <color_pars_vertex>
#include <displacementmap_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
	vViewPosition = - mvPosition.xyz;
}`,P1=`#define MATCAP
uniform vec3 diffuse;
uniform float opacity;
uniform sampler2D matcap;
varying vec3 vViewPosition;
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <normal_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	vec3 viewDir = normalize( vViewPosition );
	vec3 x = normalize( vec3( viewDir.z, 0.0, - viewDir.x ) );
	vec3 y = cross( viewDir, x );
	vec2 uv = vec2( dot( x, normal ), dot( y, normal ) ) * 0.495 + 0.5;
	#ifdef USE_MATCAP
		vec4 matcapColor = texture2D( matcap, uv );
	#else
		vec4 matcapColor = vec4( vec3( mix( 0.2, 0.8, uv.y ) ), 1.0 );
	#endif
	vec3 outgoingLight = diffuseColor.rgb * matcapColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,I1=`#define NORMAL
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	varying vec3 vViewPosition;
#endif
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	vViewPosition = - mvPosition.xyz;
#endif
}`,D1=`#define NORMAL
uniform float opacity;
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	varying vec3 vViewPosition;
#endif
#include <packing>
#include <uv_pars_fragment>
#include <normal_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( 0.0, 0.0, 0.0, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	gl_FragColor = vec4( packNormalToRGB( normal ), diffuseColor.a );
	#ifdef OPAQUE
		gl_FragColor.a = 1.0;
	#endif
}`,L1=`#define PHONG
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,U1=`#define PHONG
uniform vec3 diffuse;
uniform vec3 emissive;
uniform vec3 specular;
uniform float shininess;
uniform float opacity;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_phong_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_phong_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + reflectedLight.directSpecular + reflectedLight.indirectSpecular + totalEmissiveRadiance;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,N1=`#define STANDARD
varying vec3 vViewPosition;
#ifdef USE_TRANSMISSION
	varying vec3 vWorldPosition;
#endif
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
#ifdef USE_TRANSMISSION
	vWorldPosition = worldPosition.xyz;
#endif
}`,O1=`#define STANDARD
#ifdef PHYSICAL
	#define IOR
	#define USE_SPECULAR
#endif
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float roughness;
uniform float metalness;
uniform float opacity;
#ifdef IOR
	uniform float ior;
#endif
#ifdef USE_SPECULAR
	uniform float specularIntensity;
	uniform vec3 specularColor;
	#ifdef USE_SPECULAR_COLORMAP
		uniform sampler2D specularColorMap;
	#endif
	#ifdef USE_SPECULAR_INTENSITYMAP
		uniform sampler2D specularIntensityMap;
	#endif
#endif
#ifdef USE_CLEARCOAT
	uniform float clearcoat;
	uniform float clearcoatRoughness;
#endif
#ifdef USE_DISPERSION
	uniform float dispersion;
#endif
#ifdef USE_IRIDESCENCE
	uniform float iridescence;
	uniform float iridescenceIOR;
	uniform float iridescenceThicknessMinimum;
	uniform float iridescenceThicknessMaximum;
#endif
#ifdef USE_SHEEN
	uniform vec3 sheenColor;
	uniform float sheenRoughness;
	#ifdef USE_SHEEN_COLORMAP
		uniform sampler2D sheenColorMap;
	#endif
	#ifdef USE_SHEEN_ROUGHNESSMAP
		uniform sampler2D sheenRoughnessMap;
	#endif
#endif
#ifdef USE_ANISOTROPY
	uniform vec2 anisotropyVector;
	#ifdef USE_ANISOTROPYMAP
		uniform sampler2D anisotropyMap;
	#endif
#endif
varying vec3 vViewPosition;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <iridescence_fragment>
#include <cube_uv_reflection_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_physical_pars_fragment>
#include <fog_pars_fragment>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_physical_pars_fragment>
#include <transmission_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <clearcoat_pars_fragment>
#include <iridescence_pars_fragment>
#include <roughnessmap_pars_fragment>
#include <metalnessmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <roughnessmap_fragment>
	#include <metalnessmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <clearcoat_normal_fragment_begin>
	#include <clearcoat_normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_physical_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 totalDiffuse = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse;
	vec3 totalSpecular = reflectedLight.directSpecular + reflectedLight.indirectSpecular;
	#include <transmission_fragment>
	vec3 outgoingLight = totalDiffuse + totalSpecular + totalEmissiveRadiance;
	#ifdef USE_SHEEN
		float sheenEnergyComp = 1.0 - 0.157 * max3( material.sheenColor );
		outgoingLight = outgoingLight * sheenEnergyComp + sheenSpecularDirect + sheenSpecularIndirect;
	#endif
	#ifdef USE_CLEARCOAT
		float dotNVcc = saturate( dot( geometryClearcoatNormal, geometryViewDir ) );
		vec3 Fcc = F_Schlick( material.clearcoatF0, material.clearcoatF90, dotNVcc );
		outgoingLight = outgoingLight * ( 1.0 - material.clearcoat * Fcc ) + ( clearcoatSpecularDirect + clearcoatSpecularIndirect ) * material.clearcoat;
	#endif
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,F1=`#define TOON
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,B1=`#define TOON
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float opacity;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <gradientmap_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_toon_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_toon_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,z1=`uniform float size;
uniform float scale;
#include <common>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
#ifdef USE_POINTS_UV
	varying vec2 vUv;
	uniform mat3 uvTransform;
#endif
void main() {
	#ifdef USE_POINTS_UV
		vUv = ( uvTransform * vec3( uv, 1 ) ).xy;
	#endif
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <project_vertex>
	gl_PointSize = size;
	#ifdef USE_SIZEATTENUATION
		bool isPerspective = isPerspectiveMatrix( projectionMatrix );
		if ( isPerspective ) gl_PointSize *= ( scale / - mvPosition.z );
	#endif
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <worldpos_vertex>
	#include <fog_vertex>
}`,k1=`uniform vec3 diffuse;
uniform float opacity;
#include <common>
#include <color_pars_fragment>
#include <map_particle_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_particle_fragment>
	#include <color_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
}`,H1=`#include <common>
#include <batching_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <shadowmap_pars_vertex>
void main() {
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,V1=`uniform vec3 color;
uniform float opacity;
#include <common>
#include <packing>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <logdepthbuf_pars_fragment>
#include <shadowmap_pars_fragment>
#include <shadowmask_pars_fragment>
void main() {
	#include <logdepthbuf_fragment>
	gl_FragColor = vec4( color, opacity * ( 1.0 - getShadowMask() ) );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
}`,G1=`uniform float rotation;
uniform vec2 center;
#include <common>
#include <uv_pars_vertex>
#include <fog_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	vec4 mvPosition = modelViewMatrix[ 3 ];
	vec2 scale = vec2( length( modelMatrix[ 0 ].xyz ), length( modelMatrix[ 1 ].xyz ) );
	#ifndef USE_SIZEATTENUATION
		bool isPerspective = isPerspectiveMatrix( projectionMatrix );
		if ( isPerspective ) scale *= - mvPosition.z;
	#endif
	vec2 alignedPosition = ( position.xy - ( center - vec2( 0.5 ) ) ) * scale;
	vec2 rotatedPosition;
	rotatedPosition.x = cos( rotation ) * alignedPosition.x - sin( rotation ) * alignedPosition.y;
	rotatedPosition.y = sin( rotation ) * alignedPosition.x + cos( rotation ) * alignedPosition.y;
	mvPosition.xy += rotatedPosition;
	gl_Position = projectionMatrix * mvPosition;
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
}`,W1=`uniform vec3 diffuse;
uniform float opacity;
#include <common>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
}`,ae={alphahash_fragment:dv,alphahash_pars_fragment:fv,alphamap_fragment:pv,alphamap_pars_fragment:mv,alphatest_fragment:gv,alphatest_pars_fragment:xv,aomap_fragment:vv,aomap_pars_fragment:_v,batching_pars_vertex:yv,batching_vertex:Mv,begin_vertex:bv,beginnormal_vertex:Sv,bsdfs:Ev,iridescence_fragment:Tv,bumpmap_pars_fragment:wv,clipping_planes_fragment:Av,clipping_planes_pars_fragment:Rv,clipping_planes_pars_vertex:Cv,clipping_planes_vertex:Pv,color_fragment:Iv,color_pars_fragment:Dv,color_pars_vertex:Lv,color_vertex:Uv,common:Nv,cube_uv_reflection_fragment:Ov,defaultnormal_vertex:Fv,displacementmap_pars_vertex:Bv,displacementmap_vertex:zv,emissivemap_fragment:kv,emissivemap_pars_fragment:Hv,colorspace_fragment:Vv,colorspace_pars_fragment:Gv,envmap_fragment:Wv,envmap_common_pars_fragment:Xv,envmap_pars_fragment:Yv,envmap_pars_vertex:qv,envmap_physical_pars_fragment:s_,envmap_vertex:Zv,fog_vertex:Jv,fog_pars_vertex:Kv,fog_fragment:jv,fog_pars_fragment:Qv,gradientmap_pars_fragment:$v,lightmap_pars_fragment:t_,lights_lambert_fragment:e_,lights_lambert_pars_fragment:n_,lights_pars_begin:i_,lights_toon_fragment:r_,lights_toon_pars_fragment:o_,lights_phong_fragment:a_,lights_phong_pars_fragment:l_,lights_physical_fragment:c_,lights_physical_pars_fragment:h_,lights_fragment_begin:u_,lights_fragment_maps:d_,lights_fragment_end:f_,logdepthbuf_fragment:p_,logdepthbuf_pars_fragment:m_,logdepthbuf_pars_vertex:g_,logdepthbuf_vertex:x_,map_fragment:v_,map_pars_fragment:__,map_particle_fragment:y_,map_particle_pars_fragment:M_,metalnessmap_fragment:b_,metalnessmap_pars_fragment:S_,morphinstance_vertex:E_,morphcolor_vertex:T_,morphnormal_vertex:w_,morphtarget_pars_vertex:A_,morphtarget_vertex:R_,normal_fragment_begin:C_,normal_fragment_maps:P_,normal_pars_fragment:I_,normal_pars_vertex:D_,normal_vertex:L_,normalmap_pars_fragment:U_,clearcoat_normal_fragment_begin:N_,clearcoat_normal_fragment_maps:O_,clearcoat_pars_fragment:F_,iridescence_pars_fragment:B_,opaque_fragment:z_,packing:k_,premultiplied_alpha_fragment:H_,project_vertex:V_,dithering_fragment:G_,dithering_pars_fragment:W_,roughnessmap_fragment:X_,roughnessmap_pars_fragment:Y_,shadowmap_pars_fragment:q_,shadowmap_pars_vertex:Z_,shadowmap_vertex:J_,shadowmask_pars_fragment:K_,skinbase_vertex:j_,skinning_pars_vertex:Q_,skinning_vertex:$_,skinnormal_vertex:t1,specularmap_fragment:e1,specularmap_pars_fragment:n1,tonemapping_fragment:i1,tonemapping_pars_fragment:s1,transmission_fragment:r1,transmission_pars_fragment:o1,uv_pars_fragment:a1,uv_pars_vertex:l1,uv_vertex:c1,worldpos_vertex:h1,background_vert:u1,background_frag:d1,backgroundCube_vert:f1,backgroundCube_frag:p1,cube_vert:m1,cube_frag:g1,depth_vert:x1,depth_frag:v1,distanceRGBA_vert:_1,distanceRGBA_frag:y1,equirect_vert:M1,equirect_frag:b1,linedashed_vert:S1,linedashed_frag:E1,meshbasic_vert:T1,meshbasic_frag:w1,meshlambert_vert:A1,meshlambert_frag:R1,meshmatcap_vert:C1,meshmatcap_frag:P1,meshnormal_vert:I1,meshnormal_frag:D1,meshphong_vert:L1,meshphong_frag:U1,meshphysical_vert:N1,meshphysical_frag:O1,meshtoon_vert:F1,meshtoon_frag:B1,points_vert:z1,points_frag:k1,shadow_vert:H1,shadow_frag:V1,sprite_vert:G1,sprite_frag:W1},Ut={common:{diffuse:{value:new Mt(16777215)},opacity:{value:1},map:{value:null},mapTransform:{value:new se},alphaMap:{value:null},alphaMapTransform:{value:new se},alphaTest:{value:0}},specularmap:{specularMap:{value:null},specularMapTransform:{value:new se}},envmap:{envMap:{value:null},envMapRotation:{value:new se},flipEnvMap:{value:-1},reflectivity:{value:1},ior:{value:1.5},refractionRatio:{value:.98}},aomap:{aoMap:{value:null},aoMapIntensity:{value:1},aoMapTransform:{value:new se}},lightmap:{lightMap:{value:null},lightMapIntensity:{value:1},lightMapTransform:{value:new se}},bumpmap:{bumpMap:{value:null},bumpMapTransform:{value:new se},bumpScale:{value:1}},normalmap:{normalMap:{value:null},normalMapTransform:{value:new se},normalScale:{value:new nt(1,1)}},displacementmap:{displacementMap:{value:null},displacementMapTransform:{value:new se},displacementScale:{value:1},displacementBias:{value:0}},emissivemap:{emissiveMap:{value:null},emissiveMapTransform:{value:new se}},metalnessmap:{metalnessMap:{value:null},metalnessMapTransform:{value:new se}},roughnessmap:{roughnessMap:{value:null},roughnessMapTransform:{value:new se}},gradientmap:{gradientMap:{value:null}},fog:{fogDensity:{value:25e-5},fogNear:{value:1},fogFar:{value:2e3},fogColor:{value:new Mt(16777215)}},lights:{ambientLightColor:{value:[]},lightProbe:{value:[]},directionalLights:{value:[],properties:{direction:{},color:{}}},directionalLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},directionalShadowMap:{value:[]},directionalShadowMatrix:{value:[]},spotLights:{value:[],properties:{color:{},position:{},direction:{},distance:{},coneCos:{},penumbraCos:{},decay:{}}},spotLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},spotLightMap:{value:[]},spotShadowMap:{value:[]},spotLightMatrix:{value:[]},pointLights:{value:[],properties:{color:{},position:{},decay:{},distance:{}}},pointLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{},shadowCameraNear:{},shadowCameraFar:{}}},pointShadowMap:{value:[]},pointShadowMatrix:{value:[]},hemisphereLights:{value:[],properties:{direction:{},skyColor:{},groundColor:{}}},rectAreaLights:{value:[],properties:{color:{},position:{},width:{},height:{}}},ltc_1:{value:null},ltc_2:{value:null}},points:{diffuse:{value:new Mt(16777215)},opacity:{value:1},size:{value:1},scale:{value:1},map:{value:null},alphaMap:{value:null},alphaMapTransform:{value:new se},alphaTest:{value:0},uvTransform:{value:new se}},sprite:{diffuse:{value:new Mt(16777215)},opacity:{value:1},center:{value:new nt(.5,.5)},rotation:{value:0},map:{value:null},mapTransform:{value:new se},alphaMap:{value:null},alphaMapTransform:{value:new se},alphaTest:{value:0}}},ii={basic:{uniforms:Mn([Ut.common,Ut.specularmap,Ut.envmap,Ut.aomap,Ut.lightmap,Ut.fog]),vertexShader:ae.meshbasic_vert,fragmentShader:ae.meshbasic_frag},lambert:{uniforms:Mn([Ut.common,Ut.specularmap,Ut.envmap,Ut.aomap,Ut.lightmap,Ut.emissivemap,Ut.bumpmap,Ut.normalmap,Ut.displacementmap,Ut.fog,Ut.lights,{emissive:{value:new Mt(0)}}]),vertexShader:ae.meshlambert_vert,fragmentShader:ae.meshlambert_frag},phong:{uniforms:Mn([Ut.common,Ut.specularmap,Ut.envmap,Ut.aomap,Ut.lightmap,Ut.emissivemap,Ut.bumpmap,Ut.normalmap,Ut.displacementmap,Ut.fog,Ut.lights,{emissive:{value:new Mt(0)},specular:{value:new Mt(1118481)},shininess:{value:30}}]),vertexShader:ae.meshphong_vert,fragmentShader:ae.meshphong_frag},standard:{uniforms:Mn([Ut.common,Ut.envmap,Ut.aomap,Ut.lightmap,Ut.emissivemap,Ut.bumpmap,Ut.normalmap,Ut.displacementmap,Ut.roughnessmap,Ut.metalnessmap,Ut.fog,Ut.lights,{emissive:{value:new Mt(0)},roughness:{value:1},metalness:{value:0},envMapIntensity:{value:1}}]),vertexShader:ae.meshphysical_vert,fragmentShader:ae.meshphysical_frag},toon:{uniforms:Mn([Ut.common,Ut.aomap,Ut.lightmap,Ut.emissivemap,Ut.bumpmap,Ut.normalmap,Ut.displacementmap,Ut.gradientmap,Ut.fog,Ut.lights,{emissive:{value:new Mt(0)}}]),vertexShader:ae.meshtoon_vert,fragmentShader:ae.meshtoon_frag},matcap:{uniforms:Mn([Ut.common,Ut.bumpmap,Ut.normalmap,Ut.displacementmap,Ut.fog,{matcap:{value:null}}]),vertexShader:ae.meshmatcap_vert,fragmentShader:ae.meshmatcap_frag},points:{uniforms:Mn([Ut.points,Ut.fog]),vertexShader:ae.points_vert,fragmentShader:ae.points_frag},dashed:{uniforms:Mn([Ut.common,Ut.fog,{scale:{value:1},dashSize:{value:1},totalSize:{value:2}}]),vertexShader:ae.linedashed_vert,fragmentShader:ae.linedashed_frag},depth:{uniforms:Mn([Ut.common,Ut.displacementmap]),vertexShader:ae.depth_vert,fragmentShader:ae.depth_frag},normal:{uniforms:Mn([Ut.common,Ut.bumpmap,Ut.normalmap,Ut.displacementmap,{opacity:{value:1}}]),vertexShader:ae.meshnormal_vert,fragmentShader:ae.meshnormal_frag},sprite:{uniforms:Mn([Ut.sprite,Ut.fog]),vertexShader:ae.sprite_vert,fragmentShader:ae.sprite_frag},background:{uniforms:{uvTransform:{value:new se},t2D:{value:null},backgroundIntensity:{value:1}},vertexShader:ae.background_vert,fragmentShader:ae.background_frag},backgroundCube:{uniforms:{envMap:{value:null},flipEnvMap:{value:-1},backgroundBlurriness:{value:0},backgroundIntensity:{value:1},backgroundRotation:{value:new se}},vertexShader:ae.backgroundCube_vert,fragmentShader:ae.backgroundCube_frag},cube:{uniforms:{tCube:{value:null},tFlip:{value:-1},opacity:{value:1}},vertexShader:ae.cube_vert,fragmentShader:ae.cube_frag},equirect:{uniforms:{tEquirect:{value:null}},vertexShader:ae.equirect_vert,fragmentShader:ae.equirect_frag},distanceRGBA:{uniforms:Mn([Ut.common,Ut.displacementmap,{referencePosition:{value:new w},nearDistance:{value:1},farDistance:{value:1e3}}]),vertexShader:ae.distanceRGBA_vert,fragmentShader:ae.distanceRGBA_frag},shadow:{uniforms:Mn([Ut.lights,Ut.fog,{color:{value:new Mt(0)},opacity:{value:1}}]),vertexShader:ae.shadow_vert,fragmentShader:ae.shadow_frag}};ii.physical={uniforms:Mn([ii.standard.uniforms,{clearcoat:{value:0},clearcoatMap:{value:null},clearcoatMapTransform:{value:new se},clearcoatNormalMap:{value:null},clearcoatNormalMapTransform:{value:new se},clearcoatNormalScale:{value:new nt(1,1)},clearcoatRoughness:{value:0},clearcoatRoughnessMap:{value:null},clearcoatRoughnessMapTransform:{value:new se},dispersion:{value:0},iridescence:{value:0},iridescenceMap:{value:null},iridescenceMapTransform:{value:new se},iridescenceIOR:{value:1.3},iridescenceThicknessMinimum:{value:100},iridescenceThicknessMaximum:{value:400},iridescenceThicknessMap:{value:null},iridescenceThicknessMapTransform:{value:new se},sheen:{value:0},sheenColor:{value:new Mt(0)},sheenColorMap:{value:null},sheenColorMapTransform:{value:new se},sheenRoughness:{value:1},sheenRoughnessMap:{value:null},sheenRoughnessMapTransform:{value:new se},transmission:{value:0},transmissionMap:{value:null},transmissionMapTransform:{value:new se},transmissionSamplerSize:{value:new nt},transmissionSamplerMap:{value:null},thickness:{value:0},thicknessMap:{value:null},thicknessMapTransform:{value:new se},attenuationDistance:{value:0},attenuationColor:{value:new Mt(0)},specularColor:{value:new Mt(1,1,1)},specularColorMap:{value:null},specularColorMapTransform:{value:new se},specularIntensity:{value:1},specularIntensityMap:{value:null},specularIntensityMapTransform:{value:new se},anisotropyVector:{value:new nt},anisotropyMap:{value:null},anisotropyMapTransform:{value:new se}}]),vertexShader:ae.meshphysical_vert,fragmentShader:ae.meshphysical_frag};var pl={r:0,b:0,g:0},Ns=new kn,X1=new Xt;function Y1(s,t,e,n,i,r,o){let a=new Mt(0),l=r===!0?0:1,c,h,u=null,d=0,f=null;function m(y){let _=y.isScene===!0?y.background:null;return _&&_.isTexture&&(_=(y.backgroundBlurriness>0?e:t).get(_)),_}function x(y){let _=!1,v=m(y);v===null?p(a,l):v&&v.isColor&&(p(v,1),_=!0);let R=s.xr.getEnvironmentBlendMode();R==="additive"?n.buffers.color.setClear(0,0,0,1,o):R==="alpha-blend"&&n.buffers.color.setClear(0,0,0,0,o),(s.autoClear||_)&&(n.buffers.depth.setTest(!0),n.buffers.depth.setMask(!0),n.buffers.color.setMask(!0),s.clear(s.autoClearColor,s.autoClearDepth,s.autoClearStencil))}function g(y,_){let v=m(_);v&&(v.isCubeTexture||v.mapping===co)?(h===void 0&&(h=new zt(new Pe(1,1,1),new Te({name:"BackgroundCubeMaterial",uniforms:jr(ii.backgroundCube.uniforms),vertexShader:ii.backgroundCube.vertexShader,fragmentShader:ii.backgroundCube.fragmentShader,side:hn,depthTest:!1,depthWrite:!1,fog:!1})),h.geometry.deleteAttribute("normal"),h.geometry.deleteAttribute("uv"),h.onBeforeRender=function(R,E,A){this.matrixWorld.copyPosition(A.matrixWorld)},Object.defineProperty(h.material,"envMap",{get:function(){return this.uniforms.envMap.value}}),i.update(h)),Ns.copy(_.backgroundRotation),Ns.x*=-1,Ns.y*=-1,Ns.z*=-1,v.isCubeTexture&&v.isRenderTargetTexture===!1&&(Ns.y*=-1,Ns.z*=-1),h.material.uniforms.envMap.value=v,h.material.uniforms.flipEnvMap.value=v.isCubeTexture&&v.isRenderTargetTexture===!1?-1:1,h.material.uniforms.backgroundBlurriness.value=_.backgroundBlurriness,h.material.uniforms.backgroundIntensity.value=_.backgroundIntensity,h.material.uniforms.backgroundRotation.value.setFromMatrix4(X1.makeRotationFromEuler(Ns)),h.material.toneMapped=fe.getTransfer(v.colorSpace)!==_e,(u!==v||d!==v.version||f!==s.toneMapping)&&(h.material.needsUpdate=!0,u=v,d=v.version,f=s.toneMapping),h.layers.enableAll(),y.unshift(h,h.geometry,h.material,0,0,null)):v&&v.isTexture&&(c===void 0&&(c=new zt(new Xe(2,2),new Te({name:"BackgroundMaterial",uniforms:jr(ii.background.uniforms),vertexShader:ii.background.vertexShader,fragmentShader:ii.background.fragmentShader,side:si,depthTest:!1,depthWrite:!1,fog:!1})),c.geometry.deleteAttribute("normal"),Object.defineProperty(c.material,"map",{get:function(){return this.uniforms.t2D.value}}),i.update(c)),c.material.uniforms.t2D.value=v,c.material.uniforms.backgroundIntensity.value=_.backgroundIntensity,c.material.toneMapped=fe.getTransfer(v.colorSpace)!==_e,v.matrixAutoUpdate===!0&&v.updateMatrix(),c.material.uniforms.uvTransform.value.copy(v.matrix),(u!==v||d!==v.version||f!==s.toneMapping)&&(c.material.needsUpdate=!0,u=v,d=v.version,f=s.toneMapping),c.layers.enableAll(),y.unshift(c,c.geometry,c.material,0,0,null))}function p(y,_){y.getRGB(pl,xm(s)),n.buffers.color.setClear(pl.r,pl.g,pl.b,_,o)}return{getClearColor:function(){return a},setClearColor:function(y,_=1){a.set(y),l=_,p(a,l)},getClearAlpha:function(){return l},setClearAlpha:function(y){l=y,p(a,l)},render:x,addToRenderList:g}}function q1(s,t){let e=s.getParameter(s.MAX_VERTEX_ATTRIBS),n={},i=d(null),r=i,o=!1;function a(M,D,V,F,K){let $=!1,U=u(F,V,D);r!==U&&(r=U,c(r.object)),$=f(M,F,V,K),$&&m(M,F,V,K),K!==null&&t.update(K,s.ELEMENT_ARRAY_BUFFER),($||o)&&(o=!1,v(M,D,V,F),K!==null&&s.bindBuffer(s.ELEMENT_ARRAY_BUFFER,t.get(K).buffer))}function l(){return s.createVertexArray()}function c(M){return s.bindVertexArray(M)}function h(M){return s.deleteVertexArray(M)}function u(M,D,V){let F=V.wireframe===!0,K=n[M.id];K===void 0&&(K={},n[M.id]=K);let $=K[D.id];$===void 0&&($={},K[D.id]=$);let U=$[F];return U===void 0&&(U=d(l()),$[F]=U),U}function d(M){let D=[],V=[],F=[];for(let K=0;K<e;K++)D[K]=0,V[K]=0,F[K]=0;return{geometry:null,program:null,wireframe:!1,newAttributes:D,enabledAttributes:V,attributeDivisors:F,object:M,attributes:{},index:null}}function f(M,D,V,F){let K=r.attributes,$=D.attributes,U=0,B=V.getAttributes();for(let L in B)if(B[L].location>=0){let st=K[L],j=$[L];if(j===void 0&&(L==="instanceMatrix"&&M.instanceMatrix&&(j=M.instanceMatrix),L==="instanceColor"&&M.instanceColor&&(j=M.instanceColor)),st===void 0||st.attribute!==j||j&&st.data!==j.data)return!0;U++}return r.attributesNum!==U||r.index!==F}function m(M,D,V,F){let K={},$=D.attributes,U=0,B=V.getAttributes();for(let L in B)if(B[L].location>=0){let st=$[L];st===void 0&&(L==="instanceMatrix"&&M.instanceMatrix&&(st=M.instanceMatrix),L==="instanceColor"&&M.instanceColor&&(st=M.instanceColor));let j={};j.attribute=st,st&&st.data&&(j.data=st.data),K[L]=j,U++}r.attributes=K,r.attributesNum=U,r.index=F}function x(){let M=r.newAttributes;for(let D=0,V=M.length;D<V;D++)M[D]=0}function g(M){p(M,0)}function p(M,D){let V=r.newAttributes,F=r.enabledAttributes,K=r.attributeDivisors;V[M]=1,F[M]===0&&(s.enableVertexAttribArray(M),F[M]=1),K[M]!==D&&(s.vertexAttribDivisor(M,D),K[M]=D)}function y(){let M=r.newAttributes,D=r.enabledAttributes;for(let V=0,F=D.length;V<F;V++)D[V]!==M[V]&&(s.disableVertexAttribArray(V),D[V]=0)}function _(M,D,V,F,K,$,U){U===!0?s.vertexAttribIPointer(M,D,V,K,$):s.vertexAttribPointer(M,D,V,F,K,$)}function v(M,D,V,F){x();let K=F.attributes,$=V.getAttributes(),U=D.defaultAttributeValues;for(let B in $){let L=$[B];if(L.location>=0){let J=K[B];if(J===void 0&&(B==="instanceMatrix"&&M.instanceMatrix&&(J=M.instanceMatrix),B==="instanceColor"&&M.instanceColor&&(J=M.instanceColor)),J!==void 0){let st=J.normalized,j=J.itemSize,dt=t.get(J);if(dt===void 0)continue;let _t=dt.buffer,q=dt.type,at=dt.bytesPerElement,mt=q===s.INT||q===s.UNSIGNED_INT||J.gpuType===Th;if(J.isInterleavedBufferAttribute){let ct=J.data,yt=ct.stride,Q=J.offset;if(ct.isInstancedInterleavedBuffer){for(let St=0;St<L.locationSize;St++)p(L.location+St,ct.meshPerAttribute);M.isInstancedMesh!==!0&&F._maxInstanceCount===void 0&&(F._maxInstanceCount=ct.meshPerAttribute*ct.count)}else for(let St=0;St<L.locationSize;St++)g(L.location+St);s.bindBuffer(s.ARRAY_BUFFER,_t);for(let St=0;St<L.locationSize;St++)_(L.location+St,j/L.locationSize,q,st,yt*at,(Q+j/L.locationSize*St)*at,mt)}else{if(J.isInstancedBufferAttribute){for(let ct=0;ct<L.locationSize;ct++)p(L.location+ct,J.meshPerAttribute);M.isInstancedMesh!==!0&&F._maxInstanceCount===void 0&&(F._maxInstanceCount=J.meshPerAttribute*J.count)}else for(let ct=0;ct<L.locationSize;ct++)g(L.location+ct);s.bindBuffer(s.ARRAY_BUFFER,_t);for(let ct=0;ct<L.locationSize;ct++)_(L.location+ct,j/L.locationSize,q,st,j*at,j/L.locationSize*ct*at,mt)}}else if(U!==void 0){let st=U[B];if(st!==void 0)switch(st.length){case 2:s.vertexAttrib2fv(L.location,st);break;case 3:s.vertexAttrib3fv(L.location,st);break;case 4:s.vertexAttrib4fv(L.location,st);break;default:s.vertexAttrib1fv(L.location,st)}}}}y()}function R(){C();for(let M in n){let D=n[M];for(let V in D){let F=D[V];for(let K in F)h(F[K].object),delete F[K];delete D[V]}delete n[M]}}function E(M){if(n[M.id]===void 0)return;let D=n[M.id];for(let V in D){let F=D[V];for(let K in F)h(F[K].object),delete F[K];delete D[V]}delete n[M.id]}function A(M){for(let D in n){let V=n[D];if(V[M.id]===void 0)continue;let F=V[M.id];for(let K in F)h(F[K].object),delete F[K];delete V[M.id]}}function C(){S(),o=!0,r!==i&&(r=i,c(r.object))}function S(){i.geometry=null,i.program=null,i.wireframe=!1}return{setup:a,reset:C,resetDefaultState:S,dispose:R,releaseStatesOfGeometry:E,releaseStatesOfProgram:A,initAttributes:x,enableAttribute:g,disableUnusedAttributes:y}}function Z1(s,t,e){let n;function i(c){n=c}function r(c,h){s.drawArrays(n,c,h),e.update(h,n,1)}function o(c,h,u){u!==0&&(s.drawArraysInstanced(n,c,h,u),e.update(h,n,u))}function a(c,h,u){if(u===0)return;t.get("WEBGL_multi_draw").multiDrawArraysWEBGL(n,c,0,h,0,u);let f=0;for(let m=0;m<u;m++)f+=h[m];e.update(f,n,1)}function l(c,h,u,d){if(u===0)return;let f=t.get("WEBGL_multi_draw");if(f===null)for(let m=0;m<c.length;m++)o(c[m],h[m],d[m]);else{f.multiDrawArraysInstancedWEBGL(n,c,0,h,0,d,0,u);let m=0;for(let x=0;x<u;x++)m+=h[x]*d[x];e.update(m,n,1)}}this.setMode=i,this.render=r,this.renderInstances=o,this.renderMultiDraw=a,this.renderMultiDrawInstances=l}function J1(s,t,e,n){let i;function r(){if(i!==void 0)return i;if(t.has("EXT_texture_filter_anisotropic")===!0){let A=t.get("EXT_texture_filter_anisotropic");i=s.getParameter(A.MAX_TEXTURE_MAX_ANISOTROPY_EXT)}else i=0;return i}function o(A){return!(A!==cn&&n.convert(A)!==s.getParameter(s.IMPLEMENTATION_COLOR_READ_FORMAT))}function a(A){let C=A===fn&&(t.has("EXT_color_buffer_half_float")||t.has("EXT_color_buffer_float"));return!(A!==Zn&&n.convert(A)!==s.getParameter(s.IMPLEMENTATION_COLOR_READ_TYPE)&&A!==In&&!C)}function l(A){if(A==="highp"){if(s.getShaderPrecisionFormat(s.VERTEX_SHADER,s.HIGH_FLOAT).precision>0&&s.getShaderPrecisionFormat(s.FRAGMENT_SHADER,s.HIGH_FLOAT).precision>0)return"highp";A="mediump"}return A==="mediump"&&s.getShaderPrecisionFormat(s.VERTEX_SHADER,s.MEDIUM_FLOAT).precision>0&&s.getShaderPrecisionFormat(s.FRAGMENT_SHADER,s.MEDIUM_FLOAT).precision>0?"mediump":"lowp"}let c=e.precision!==void 0?e.precision:"highp",h=l(c);h!==c&&(console.warn("THREE.WebGLRenderer:",c,"not supported, using",h,"instead."),c=h);let u=e.logarithmicDepthBuffer===!0,d=e.reverseDepthBuffer===!0&&t.has("EXT_clip_control"),f=s.getParameter(s.MAX_TEXTURE_IMAGE_UNITS),m=s.getParameter(s.MAX_VERTEX_TEXTURE_IMAGE_UNITS),x=s.getParameter(s.MAX_TEXTURE_SIZE),g=s.getParameter(s.MAX_CUBE_MAP_TEXTURE_SIZE),p=s.getParameter(s.MAX_VERTEX_ATTRIBS),y=s.getParameter(s.MAX_VERTEX_UNIFORM_VECTORS),_=s.getParameter(s.MAX_VARYING_VECTORS),v=s.getParameter(s.MAX_FRAGMENT_UNIFORM_VECTORS),R=m>0,E=s.getParameter(s.MAX_SAMPLES);return{isWebGL2:!0,getMaxAnisotropy:r,getMaxPrecision:l,textureFormatReadable:o,textureTypeReadable:a,precision:c,logarithmicDepthBuffer:u,reverseDepthBuffer:d,maxTextures:f,maxVertexTextures:m,maxTextureSize:x,maxCubemapSize:g,maxAttributes:p,maxVertexUniforms:y,maxVaryings:_,maxFragmentUniforms:v,vertexTextures:R,maxSamples:E}}function K1(s){let t=this,e=null,n=0,i=!1,r=!1,o=new Yn,a=new se,l={value:null,needsUpdate:!1};this.uniform=l,this.numPlanes=0,this.numIntersection=0,this.init=function(u,d){let f=u.length!==0||d||n!==0||i;return i=d,n=u.length,f},this.beginShadows=function(){r=!0,h(null)},this.endShadows=function(){r=!1},this.setGlobalState=function(u,d){e=h(u,d,0)},this.setState=function(u,d,f){let m=u.clippingPlanes,x=u.clipIntersection,g=u.clipShadows,p=s.get(u);if(!i||m===null||m.length===0||r&&!g)r?h(null):c();else{let y=r?0:n,_=y*4,v=p.clippingState||null;l.value=v,v=h(m,d,_,f);for(let R=0;R!==_;++R)v[R]=e[R];p.clippingState=v,this.numIntersection=x?this.numPlanes:0,this.numPlanes+=y}};function c(){l.value!==e&&(l.value=e,l.needsUpdate=n>0),t.numPlanes=n,t.numIntersection=0}function h(u,d,f,m){let x=u!==null?u.length:0,g=null;if(x!==0){if(g=l.value,m!==!0||g===null){let p=f+x*4,y=d.matrixWorldInverse;a.getNormalMatrix(y),(g===null||g.length<p)&&(g=new Float32Array(p));for(let _=0,v=f;_!==x;++_,v+=4)o.copy(u[_]).applyMatrix4(y,a),o.normal.toArray(g,v),g[v+3]=o.constant}l.value=g,l.needsUpdate=!0}return t.numPlanes=x,t.numIntersection=0,g}}function j1(s){let t=new WeakMap;function e(o,a){return a===ea?o.mapping=Vi:a===na&&(o.mapping=xs),o}function n(o){if(o&&o.isTexture){let a=o.mapping;if(a===ea||a===na)if(t.has(o)){let l=t.get(o).texture;return e(l,o.mapping)}else{let l=o.image;if(l&&l.height>0){let c=new Ac(l.height);return c.fromEquirectangularTexture(s,o),t.set(o,c),o.addEventListener("dispose",i),e(c.texture,o.mapping)}else return null}}return o}function i(o){let a=o.target;a.removeEventListener("dispose",i);let l=t.get(a);l!==void 0&&(t.delete(a),l.dispose())}function r(){t=new WeakMap}return{get:n,dispose:r}}var xi=class extends Qr{constructor(t=-1,e=1,n=1,i=-1,r=.1,o=2e3){super(),this.isOrthographicCamera=!0,this.type="OrthographicCamera",this.zoom=1,this.view=null,this.left=t,this.right=e,this.top=n,this.bottom=i,this.near=r,this.far=o,this.updateProjectionMatrix()}copy(t,e){return super.copy(t,e),this.left=t.left,this.right=t.right,this.top=t.top,this.bottom=t.bottom,this.near=t.near,this.far=t.far,this.zoom=t.zoom,this.view=t.view===null?null:Object.assign({},t.view),this}setViewOffset(t,e,n,i,r,o){this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=t,this.view.fullHeight=e,this.view.offsetX=n,this.view.offsetY=i,this.view.width=r,this.view.height=o,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){let t=(this.right-this.left)/(2*this.zoom),e=(this.top-this.bottom)/(2*this.zoom),n=(this.right+this.left)/2,i=(this.top+this.bottom)/2,r=n-t,o=n+t,a=i+e,l=i-e;if(this.view!==null&&this.view.enabled){let c=(this.right-this.left)/this.view.fullWidth/this.zoom,h=(this.top-this.bottom)/this.view.fullHeight/this.zoom;r+=c*this.view.offsetX,o=r+c*this.view.width,a-=h*this.view.offsetY,l=a-h*this.view.height}this.projectionMatrix.makeOrthographic(r,o,a,l,this.near,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(t){let e=super.toJSON(t);return e.object.zoom=this.zoom,e.object.left=this.left,e.object.right=this.right,e.object.top=this.top,e.object.bottom=this.bottom,e.object.near=this.near,e.object.far=this.far,this.view!==null&&(e.object.view=Object.assign({},this.view)),e}},Vr=4,yp=[.125,.215,.35,.446,.526,.582],Ys=20,yu=new xi,Mp=new Mt,Mu=null,bu=0,Su=0,Eu=!1,Xs=(1+Math.sqrt(5))/2,Ur=1/Xs,bp=[new w(-Xs,Ur,0),new w(Xs,Ur,0),new w(-Ur,0,Xs),new w(Ur,0,Xs),new w(0,Xs,-Ur),new w(0,Xs,Ur),new w(-1,1,-1),new w(1,1,-1),new w(-1,1,1),new w(1,1,1)],nr=class{constructor(t){this._renderer=t,this._pingPongRenderTarget=null,this._lodMax=0,this._cubeSize=0,this._lodPlanes=[],this._sizeLods=[],this._sigmas=[],this._blurMaterial=null,this._cubemapMaterial=null,this._equirectMaterial=null,this._compileMaterial(this._blurMaterial)}fromScene(t,e=0,n=.1,i=100){Mu=this._renderer.getRenderTarget(),bu=this._renderer.getActiveCubeFace(),Su=this._renderer.getActiveMipmapLevel(),Eu=this._renderer.xr.enabled,this._renderer.xr.enabled=!1,this._setSize(256);let r=this._allocateTargets();return r.depthBuffer=!0,this._sceneToCubeUV(t,n,i,r),e>0&&this._blur(r,0,0,e),this._applyPMREM(r),this._cleanup(r),r}fromEquirectangular(t,e=null){return this._fromTexture(t,e)}fromCubemap(t,e=null){return this._fromTexture(t,e)}compileCubemapShader(){this._cubemapMaterial===null&&(this._cubemapMaterial=Tp(),this._compileMaterial(this._cubemapMaterial))}compileEquirectangularShader(){this._equirectMaterial===null&&(this._equirectMaterial=Ep(),this._compileMaterial(this._equirectMaterial))}dispose(){this._dispose(),this._cubemapMaterial!==null&&this._cubemapMaterial.dispose(),this._equirectMaterial!==null&&this._equirectMaterial.dispose()}_setSize(t){this._lodMax=Math.floor(Math.log2(t)),this._cubeSize=Math.pow(2,this._lodMax)}_dispose(){this._blurMaterial!==null&&this._blurMaterial.dispose(),this._pingPongRenderTarget!==null&&this._pingPongRenderTarget.dispose();for(let t=0;t<this._lodPlanes.length;t++)this._lodPlanes[t].dispose()}_cleanup(t){this._renderer.setRenderTarget(Mu,bu,Su),this._renderer.xr.enabled=Eu,t.scissorTest=!1,ml(t,0,0,t.width,t.height)}_fromTexture(t,e){t.mapping===Vi||t.mapping===xs?this._setSize(t.image.length===0?16:t.image[0].width||t.image[0].image.width):this._setSize(t.image.width/4),Mu=this._renderer.getRenderTarget(),bu=this._renderer.getActiveCubeFace(),Su=this._renderer.getActiveMipmapLevel(),Eu=this._renderer.xr.enabled,this._renderer.xr.enabled=!1;let n=e||this._allocateTargets();return this._textureToCubeUV(t,n),this._applyPMREM(n),this._cleanup(n),n}_allocateTargets(){let t=3*Math.max(this._cubeSize,112),e=4*this._cubeSize,n={magFilter:Ve,minFilter:Ve,generateMipmaps:!1,type:fn,format:cn,colorSpace:Qi,depthBuffer:!1},i=Sp(t,e,n);if(this._pingPongRenderTarget===null||this._pingPongRenderTarget.width!==t||this._pingPongRenderTarget.height!==e){this._pingPongRenderTarget!==null&&this._dispose(),this._pingPongRenderTarget=Sp(t,e,n);let{_lodMax:r}=this;({sizeLods:this._sizeLods,lodPlanes:this._lodPlanes,sigmas:this._sigmas}=Q1(r)),this._blurMaterial=$1(r,t,e)}return i}_compileMaterial(t){let e=new zt(this._lodPlanes[0],t);this._renderer.compile(e,yu)}_sceneToCubeUV(t,e,n,i){let a=new We(90,1,e,n),l=[1,-1,1,1,1,1],c=[1,1,1,-1,-1,-1],h=this._renderer,u=h.autoClear,d=h.toneMapping;h.getClearColor(Mp),h.toneMapping=ki,h.autoClear=!1;let f=new de({name:"PMREM.Background",side:hn,depthWrite:!1,depthTest:!1}),m=new zt(new Pe,f),x=!1,g=t.background;g?g.isColor&&(f.color.copy(g),t.background=null,x=!0):(f.color.copy(Mp),x=!0);for(let p=0;p<6;p++){let y=p%3;y===0?(a.up.set(0,l[p],0),a.lookAt(c[p],0,0)):y===1?(a.up.set(0,0,l[p]),a.lookAt(0,c[p],0)):(a.up.set(0,l[p],0),a.lookAt(0,0,c[p]));let _=this._cubeSize;ml(i,y*_,p>2?_:0,_,_),h.setRenderTarget(i),x&&h.render(m,a),h.render(t,a)}m.geometry.dispose(),m.material.dispose(),h.toneMapping=d,h.autoClear=u,t.background=g}_textureToCubeUV(t,e){let n=this._renderer,i=t.mapping===Vi||t.mapping===xs;i?(this._cubemapMaterial===null&&(this._cubemapMaterial=Tp()),this._cubemapMaterial.uniforms.flipEnvMap.value=t.isRenderTargetTexture===!1?-1:1):this._equirectMaterial===null&&(this._equirectMaterial=Ep());let r=i?this._cubemapMaterial:this._equirectMaterial,o=new zt(this._lodPlanes[0],r),a=r.uniforms;a.envMap.value=t;let l=this._cubeSize;ml(e,0,0,3*l,2*l),n.setRenderTarget(e),n.render(o,yu)}_applyPMREM(t){let e=this._renderer,n=e.autoClear;e.autoClear=!1;let i=this._lodPlanes.length;for(let r=1;r<i;r++){let o=Math.sqrt(this._sigmas[r]*this._sigmas[r]-this._sigmas[r-1]*this._sigmas[r-1]),a=bp[(i-r-1)%bp.length];this._blur(t,r-1,r,o,a)}e.autoClear=n}_blur(t,e,n,i,r){let o=this._pingPongRenderTarget;this._halfBlur(t,o,e,n,i,"latitudinal",r),this._halfBlur(o,t,n,n,i,"longitudinal",r)}_halfBlur(t,e,n,i,r,o,a){let l=this._renderer,c=this._blurMaterial;o!=="latitudinal"&&o!=="longitudinal"&&console.error("blur direction must be either latitudinal or longitudinal!");let h=3,u=new zt(this._lodPlanes[i],c),d=c.uniforms,f=this._sizeLods[n]-1,m=isFinite(r)?Math.PI/(2*f):2*Math.PI/(2*Ys-1),x=r/m,g=isFinite(r)?1+Math.floor(h*x):Ys;g>Ys&&console.warn(`sigmaRadians, ${r}, is too large and will clip, as it requested ${g} samples when the maximum is set to ${Ys}`);let p=[],y=0;for(let A=0;A<Ys;++A){let C=A/x,S=Math.exp(-C*C/2);p.push(S),A===0?y+=S:A<g&&(y+=2*S)}for(let A=0;A<p.length;A++)p[A]=p[A]/y;d.envMap.value=t.texture,d.samples.value=g,d.weights.value=p,d.latitudinal.value=o==="latitudinal",a&&(d.poleAxis.value=a);let{_lodMax:_}=this;d.dTheta.value=m,d.mipInt.value=_-n;let v=this._sizeLods[i],R=3*v*(i>_-Vr?i-_+Vr:0),E=4*(this._cubeSize-v);ml(e,R,E,3*v,2*v),l.setRenderTarget(e),l.render(u,yu)}};function Q1(s){let t=[],e=[],n=[],i=s,r=s-Vr+1+yp.length;for(let o=0;o<r;o++){let a=Math.pow(2,i);e.push(a);let l=1/a;o>s-Vr?l=yp[o-s+Vr-1]:o===0&&(l=0),n.push(l);let c=1/(a-2),h=-c,u=1+c,d=[h,h,u,h,u,u,h,h,u,u,h,u],f=6,m=6,x=3,g=2,p=1,y=new Float32Array(x*m*f),_=new Float32Array(g*m*f),v=new Float32Array(p*m*f);for(let E=0;E<f;E++){let A=E%3*2/3-1,C=E>2?0:-1,S=[A,C,0,A+2/3,C,0,A+2/3,C+1,0,A,C,0,A+2/3,C+1,0,A,C+1,0];y.set(S,x*m*E),_.set(d,g*m*E);let M=[E,E,E,E,E,E];v.set(M,p*m*E)}let R=new $t;R.setAttribute("position",new pe(y,x)),R.setAttribute("uv",new pe(_,g)),R.setAttribute("faceIndex",new pe(v,p)),t.push(R),i>Vr&&i--}return{lodPlanes:t,sizeLods:e,sigmas:n}}function Sp(s,t,e){let n=new Ue(s,t,e);return n.texture.mapping=co,n.texture.name="PMREM.cubeUv",n.scissorTest=!0,n}function ml(s,t,e,n,i){s.viewport.set(t,e,n,i),s.scissor.set(t,e,n,i)}function $1(s,t,e){let n=new Float32Array(Ys),i=new w(0,1,0);return new Te({name:"SphericalGaussianBlur",defines:{n:Ys,CUBEUV_TEXEL_WIDTH:1/t,CUBEUV_TEXEL_HEIGHT:1/e,CUBEUV_MAX_MIP:`${s}.0`},uniforms:{envMap:{value:null},samples:{value:1},weights:{value:n},latitudinal:{value:!1},dTheta:{value:0},mipInt:{value:0},poleAxis:{value:i}},vertexShader:Tf(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			varying vec3 vOutputDirection;

			uniform sampler2D envMap;
			uniform int samples;
			uniform float weights[ n ];
			uniform bool latitudinal;
			uniform float dTheta;
			uniform float mipInt;
			uniform vec3 poleAxis;

			#define ENVMAP_TYPE_CUBE_UV
			#include <cube_uv_reflection_fragment>

			vec3 getSample( float theta, vec3 axis ) {

				float cosTheta = cos( theta );
				// Rodrigues' axis-angle rotation
				vec3 sampleDirection = vOutputDirection * cosTheta
					+ cross( axis, vOutputDirection ) * sin( theta )
					+ axis * dot( axis, vOutputDirection ) * ( 1.0 - cosTheta );

				return bilinearCubeUV( envMap, sampleDirection, mipInt );

			}

			void main() {

				vec3 axis = latitudinal ? poleAxis : cross( poleAxis, vOutputDirection );

				if ( all( equal( axis, vec3( 0.0 ) ) ) ) {

					axis = vec3( vOutputDirection.z, 0.0, - vOutputDirection.x );

				}

				axis = normalize( axis );

				gl_FragColor = vec4( 0.0, 0.0, 0.0, 1.0 );
				gl_FragColor.rgb += weights[ 0 ] * getSample( 0.0, axis );

				for ( int i = 1; i < n; i++ ) {

					if ( i >= samples ) {

						break;

					}

					float theta = dTheta * float( i );
					gl_FragColor.rgb += weights[ i ] * getSample( -1.0 * theta, axis );
					gl_FragColor.rgb += weights[ i ] * getSample( theta, axis );

				}

			}
		`,blending:Ke,depthTest:!1,depthWrite:!1})}function Ep(){return new Te({name:"EquirectangularToCubeUV",uniforms:{envMap:{value:null}},vertexShader:Tf(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			varying vec3 vOutputDirection;

			uniform sampler2D envMap;

			#include <common>

			void main() {

				vec3 outputDirection = normalize( vOutputDirection );
				vec2 uv = equirectUv( outputDirection );

				gl_FragColor = vec4( texture2D ( envMap, uv ).rgb, 1.0 );

			}
		`,blending:Ke,depthTest:!1,depthWrite:!1})}function Tp(){return new Te({name:"CubemapToCubeUV",uniforms:{envMap:{value:null},flipEnvMap:{value:-1}},vertexShader:Tf(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			uniform float flipEnvMap;

			varying vec3 vOutputDirection;

			uniform samplerCube envMap;

			void main() {

				gl_FragColor = textureCube( envMap, vec3( flipEnvMap * vOutputDirection.x, vOutputDirection.yz ) );

			}
		`,blending:Ke,depthTest:!1,depthWrite:!1})}function Tf(){return`

		precision mediump float;
		precision mediump int;

		attribute float faceIndex;

		varying vec3 vOutputDirection;

		// RH coordinate system; PMREM face-indexing convention
		vec3 getDirection( vec2 uv, float face ) {

			uv = 2.0 * uv - 1.0;

			vec3 direction = vec3( uv, 1.0 );

			if ( face == 0.0 ) {

				direction = direction.zyx; // ( 1, v, u ) pos x

			} else if ( face == 1.0 ) {

				direction = direction.xzy;
				direction.xz *= -1.0; // ( -u, 1, -v ) pos y

			} else if ( face == 2.0 ) {

				direction.x *= -1.0; // ( -u, v, 1 ) pos z

			} else if ( face == 3.0 ) {

				direction = direction.zyx;
				direction.xz *= -1.0; // ( -1, v, -u ) neg x

			} else if ( face == 4.0 ) {

				direction = direction.xzy;
				direction.xy *= -1.0; // ( -u, -1, v ) neg y

			} else if ( face == 5.0 ) {

				direction.z *= -1.0; // ( u, v, -1 ) neg z

			}

			return direction;

		}

		void main() {

			vOutputDirection = getDirection( uv, faceIndex );
			gl_Position = vec4( position, 1.0 );

		}
	`}function ty(s){let t=new WeakMap,e=null;function n(a){if(a&&a.isTexture){let l=a.mapping,c=l===ea||l===na,h=l===Vi||l===xs;if(c||h){let u=t.get(a),d=u!==void 0?u.texture.pmremVersion:0;if(a.isRenderTargetTexture&&a.pmremVersion!==d)return e===null&&(e=new nr(s)),u=c?e.fromEquirectangular(a,u):e.fromCubemap(a,u),u.texture.pmremVersion=a.pmremVersion,t.set(a,u),u.texture;if(u!==void 0)return u.texture;{let f=a.image;return c&&f&&f.height>0||h&&f&&i(f)?(e===null&&(e=new nr(s)),u=c?e.fromEquirectangular(a):e.fromCubemap(a),u.texture.pmremVersion=a.pmremVersion,t.set(a,u),a.addEventListener("dispose",r),u.texture):null}}}return a}function i(a){let l=0,c=6;for(let h=0;h<c;h++)a[h]!==void 0&&l++;return l===c}function r(a){let l=a.target;l.removeEventListener("dispose",r);let c=t.get(l);c!==void 0&&(t.delete(l),c.dispose())}function o(){t=new WeakMap,e!==null&&(e.dispose(),e=null)}return{get:n,dispose:o}}function ey(s){let t={};function e(n){if(t[n]!==void 0)return t[n];let i;switch(n){case"WEBGL_depth_texture":i=s.getExtension("WEBGL_depth_texture")||s.getExtension("MOZ_WEBGL_depth_texture")||s.getExtension("WEBKIT_WEBGL_depth_texture");break;case"EXT_texture_filter_anisotropic":i=s.getExtension("EXT_texture_filter_anisotropic")||s.getExtension("MOZ_EXT_texture_filter_anisotropic")||s.getExtension("WEBKIT_EXT_texture_filter_anisotropic");break;case"WEBGL_compressed_texture_s3tc":i=s.getExtension("WEBGL_compressed_texture_s3tc")||s.getExtension("MOZ_WEBGL_compressed_texture_s3tc")||s.getExtension("WEBKIT_WEBGL_compressed_texture_s3tc");break;case"WEBGL_compressed_texture_pvrtc":i=s.getExtension("WEBGL_compressed_texture_pvrtc")||s.getExtension("WEBKIT_WEBGL_compressed_texture_pvrtc");break;default:i=s.getExtension(n)}return t[n]=i,i}return{has:function(n){return e(n)!==null},init:function(){e("EXT_color_buffer_float"),e("WEBGL_clip_cull_distance"),e("OES_texture_float_linear"),e("EXT_color_buffer_half_float"),e("WEBGL_multisampled_render_to_texture"),e("WEBGL_render_shared_exponent")},get:function(n){let i=e(n);return i===null&&Ho("THREE.WebGLRenderer: "+n+" extension not supported."),i}}}function ny(s,t,e,n){let i={},r=new WeakMap;function o(u){let d=u.target;d.index!==null&&t.remove(d.index);for(let m in d.attributes)t.remove(d.attributes[m]);for(let m in d.morphAttributes){let x=d.morphAttributes[m];for(let g=0,p=x.length;g<p;g++)t.remove(x[g])}d.removeEventListener("dispose",o),delete i[d.id];let f=r.get(d);f&&(t.remove(f),r.delete(d)),n.releaseStatesOfGeometry(d),d.isInstancedBufferGeometry===!0&&delete d._maxInstanceCount,e.memory.geometries--}function a(u,d){return i[d.id]===!0||(d.addEventListener("dispose",o),i[d.id]=!0,e.memory.geometries++),d}function l(u){let d=u.attributes;for(let m in d)t.update(d[m],s.ARRAY_BUFFER);let f=u.morphAttributes;for(let m in f){let x=f[m];for(let g=0,p=x.length;g<p;g++)t.update(x[g],s.ARRAY_BUFFER)}}function c(u){let d=[],f=u.index,m=u.attributes.position,x=0;if(f!==null){let y=f.array;x=f.version;for(let _=0,v=y.length;_<v;_+=3){let R=y[_+0],E=y[_+1],A=y[_+2];d.push(R,E,E,A,A,R)}}else if(m!==void 0){let y=m.array;x=m.version;for(let _=0,v=y.length/3-1;_<v;_+=3){let R=_+0,E=_+1,A=_+2;d.push(R,E,E,A,A,R)}}else return;let g=new(pm(d)?ua:ha)(d,1);g.version=x;let p=r.get(u);p&&t.remove(p),r.set(u,g)}function h(u){let d=r.get(u);if(d){let f=u.index;f!==null&&d.version<f.version&&c(u)}else c(u);return r.get(u)}return{get:a,update:l,getWireframeAttribute:h}}function iy(s,t,e){let n;function i(d){n=d}let r,o;function a(d){r=d.type,o=d.bytesPerElement}function l(d,f){s.drawElements(n,f,r,d*o),e.update(f,n,1)}function c(d,f,m){m!==0&&(s.drawElementsInstanced(n,f,r,d*o,m),e.update(f,n,m))}function h(d,f,m){if(m===0)return;t.get("WEBGL_multi_draw").multiDrawElementsWEBGL(n,f,0,r,d,0,m);let g=0;for(let p=0;p<m;p++)g+=f[p];e.update(g,n,1)}function u(d,f,m,x){if(m===0)return;let g=t.get("WEBGL_multi_draw");if(g===null)for(let p=0;p<d.length;p++)c(d[p]/o,f[p],x[p]);else{g.multiDrawElementsInstancedWEBGL(n,f,0,r,d,0,x,0,m);let p=0;for(let y=0;y<m;y++)p+=f[y]*x[y];e.update(p,n,1)}}this.setMode=i,this.setIndex=a,this.render=l,this.renderInstances=c,this.renderMultiDraw=h,this.renderMultiDrawInstances=u}function sy(s){let t={geometries:0,textures:0},e={frame:0,calls:0,triangles:0,points:0,lines:0};function n(r,o,a){switch(e.calls++,o){case s.TRIANGLES:e.triangles+=a*(r/3);break;case s.LINES:e.lines+=a*(r/2);break;case s.LINE_STRIP:e.lines+=a*(r-1);break;case s.LINE_LOOP:e.lines+=a*r;break;case s.POINTS:e.points+=a*r;break;default:console.error("THREE.WebGLInfo: Unknown draw mode:",o);break}}function i(){e.calls=0,e.triangles=0,e.points=0,e.lines=0}return{memory:t,render:e,programs:null,autoReset:!0,reset:i,update:n}}function ry(s,t,e){let n=new WeakMap,i=new me;function r(o,a,l){let c=o.morphTargetInfluences,h=a.morphAttributes.position||a.morphAttributes.normal||a.morphAttributes.color,u=h!==void 0?h.length:0,d=n.get(a);if(d===void 0||d.count!==u){let S=function(){A.dispose(),n.delete(a),a.removeEventListener("dispose",S)};d!==void 0&&d.texture.dispose();let f=a.morphAttributes.position!==void 0,m=a.morphAttributes.normal!==void 0,x=a.morphAttributes.color!==void 0,g=a.morphAttributes.position||[],p=a.morphAttributes.normal||[],y=a.morphAttributes.color||[],_=0;f===!0&&(_=1),m===!0&&(_=2),x===!0&&(_=3);let v=a.attributes.position.count*_,R=1;v>t.maxTextureSize&&(R=Math.ceil(v/t.maxTextureSize),v=t.maxTextureSize);let E=new Float32Array(v*R*4*u),A=new Jr(E,v,R,u);A.type=In,A.needsUpdate=!0;let C=_*4;for(let M=0;M<u;M++){let D=g[M],V=p[M],F=y[M],K=v*R*4*M;for(let $=0;$<D.count;$++){let U=$*C;f===!0&&(i.fromBufferAttribute(D,$),E[K+U+0]=i.x,E[K+U+1]=i.y,E[K+U+2]=i.z,E[K+U+3]=0),m===!0&&(i.fromBufferAttribute(V,$),E[K+U+4]=i.x,E[K+U+5]=i.y,E[K+U+6]=i.z,E[K+U+7]=0),x===!0&&(i.fromBufferAttribute(F,$),E[K+U+8]=i.x,E[K+U+9]=i.y,E[K+U+10]=i.z,E[K+U+11]=F.itemSize===4?i.w:1)}}d={count:u,texture:A,size:new nt(v,R)},n.set(a,d),a.addEventListener("dispose",S)}if(o.isInstancedMesh===!0&&o.morphTexture!==null)l.getUniforms().setValue(s,"morphTexture",o.morphTexture,e);else{let f=0;for(let x=0;x<c.length;x++)f+=c[x];let m=a.morphTargetsRelative?1:1-f;l.getUniforms().setValue(s,"morphTargetBaseInfluence",m),l.getUniforms().setValue(s,"morphTargetInfluences",c)}l.getUniforms().setValue(s,"morphTargetsTexture",d.texture,e),l.getUniforms().setValue(s,"morphTargetsTextureSize",d.size)}return{update:r}}function oy(s,t,e,n){let i=new WeakMap;function r(l){let c=n.render.frame,h=l.geometry,u=t.get(l,h);if(i.get(u)!==c&&(t.update(u),i.set(u,c)),l.isInstancedMesh&&(l.hasEventListener("dispose",a)===!1&&l.addEventListener("dispose",a),i.get(l)!==c&&(e.update(l.instanceMatrix,s.ARRAY_BUFFER),l.instanceColor!==null&&e.update(l.instanceColor,s.ARRAY_BUFFER),i.set(l,c))),l.isSkinnedMesh){let d=l.skeleton;i.get(d)!==c&&(d.update(),i.set(d,c))}return u}function o(){i=new WeakMap}function a(l){let c=l.target;c.removeEventListener("dispose",a),e.remove(c.instanceMatrix),c.instanceColor!==null&&e.remove(c.instanceColor)}return{update:r,dispose:o}}var ir=class extends $e{constructor(t,e,n,i,r,o,a,l,c,h=js){if(h!==js&&h!==Xi)throw new Error("DepthTexture format must be either THREE.DepthFormat or THREE.DepthStencilFormat");n===void 0&&h===js&&(n=Gi),n===void 0&&h===Xi&&(n=Wi),super(null,i,r,o,a,l,h,n,c),this.isDepthTexture=!0,this.image={width:t,height:e},this.magFilter=a!==void 0?a:je,this.minFilter=l!==void 0?l:je,this.flipY=!1,this.generateMipmaps=!1,this.compareFunction=null}copy(t){return super.copy(t),this.compareFunction=t.compareFunction,this}toJSON(t){let e=super.toJSON(t);return this.compareFunction!==null&&(e.compareFunction=this.compareFunction),e}},_m=new $e,wp=new ir(1,1),ym=new Jr,Mm=new ca,bm=new tr,Ap=[],Rp=[],Cp=new Float32Array(16),Pp=new Float32Array(9),Ip=new Float32Array(4);function ho(s,t,e){let n=s[0];if(n<=0||n>0)return s;let i=t*e,r=Ap[i];if(r===void 0&&(r=new Float32Array(i),Ap[i]=r),t!==0){n.toArray(r,0);for(let o=1,a=0;o!==t;++o)a+=e,s[o].toArray(r,a)}return r}function nn(s,t){if(s.length!==t.length)return!1;for(let e=0,n=s.length;e<n;e++)if(s[e]!==t[e])return!1;return!0}function sn(s,t){for(let e=0,n=t.length;e<n;e++)s[e]=t[e]}function Dh(s,t){let e=Rp[t];e===void 0&&(e=new Int32Array(t),Rp[t]=e);for(let n=0;n!==t;++n)e[n]=s.allocateTextureUnit();return e}function ay(s,t){let e=this.cache;e[0]!==t&&(s.uniform1f(this.addr,t),e[0]=t)}function ly(s,t){let e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y)&&(s.uniform2f(this.addr,t.x,t.y),e[0]=t.x,e[1]=t.y);else{if(nn(e,t))return;s.uniform2fv(this.addr,t),sn(e,t)}}function cy(s,t){let e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z)&&(s.uniform3f(this.addr,t.x,t.y,t.z),e[0]=t.x,e[1]=t.y,e[2]=t.z);else if(t.r!==void 0)(e[0]!==t.r||e[1]!==t.g||e[2]!==t.b)&&(s.uniform3f(this.addr,t.r,t.g,t.b),e[0]=t.r,e[1]=t.g,e[2]=t.b);else{if(nn(e,t))return;s.uniform3fv(this.addr,t),sn(e,t)}}function hy(s,t){let e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z||e[3]!==t.w)&&(s.uniform4f(this.addr,t.x,t.y,t.z,t.w),e[0]=t.x,e[1]=t.y,e[2]=t.z,e[3]=t.w);else{if(nn(e,t))return;s.uniform4fv(this.addr,t),sn(e,t)}}function uy(s,t){let e=this.cache,n=t.elements;if(n===void 0){if(nn(e,t))return;s.uniformMatrix2fv(this.addr,!1,t),sn(e,t)}else{if(nn(e,n))return;Ip.set(n),s.uniformMatrix2fv(this.addr,!1,Ip),sn(e,n)}}function dy(s,t){let e=this.cache,n=t.elements;if(n===void 0){if(nn(e,t))return;s.uniformMatrix3fv(this.addr,!1,t),sn(e,t)}else{if(nn(e,n))return;Pp.set(n),s.uniformMatrix3fv(this.addr,!1,Pp),sn(e,n)}}function fy(s,t){let e=this.cache,n=t.elements;if(n===void 0){if(nn(e,t))return;s.uniformMatrix4fv(this.addr,!1,t),sn(e,t)}else{if(nn(e,n))return;Cp.set(n),s.uniformMatrix4fv(this.addr,!1,Cp),sn(e,n)}}function py(s,t){let e=this.cache;e[0]!==t&&(s.uniform1i(this.addr,t),e[0]=t)}function my(s,t){let e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y)&&(s.uniform2i(this.addr,t.x,t.y),e[0]=t.x,e[1]=t.y);else{if(nn(e,t))return;s.uniform2iv(this.addr,t),sn(e,t)}}function gy(s,t){let e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z)&&(s.uniform3i(this.addr,t.x,t.y,t.z),e[0]=t.x,e[1]=t.y,e[2]=t.z);else{if(nn(e,t))return;s.uniform3iv(this.addr,t),sn(e,t)}}function xy(s,t){let e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z||e[3]!==t.w)&&(s.uniform4i(this.addr,t.x,t.y,t.z,t.w),e[0]=t.x,e[1]=t.y,e[2]=t.z,e[3]=t.w);else{if(nn(e,t))return;s.uniform4iv(this.addr,t),sn(e,t)}}function vy(s,t){let e=this.cache;e[0]!==t&&(s.uniform1ui(this.addr,t),e[0]=t)}function _y(s,t){let e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y)&&(s.uniform2ui(this.addr,t.x,t.y),e[0]=t.x,e[1]=t.y);else{if(nn(e,t))return;s.uniform2uiv(this.addr,t),sn(e,t)}}function yy(s,t){let e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z)&&(s.uniform3ui(this.addr,t.x,t.y,t.z),e[0]=t.x,e[1]=t.y,e[2]=t.z);else{if(nn(e,t))return;s.uniform3uiv(this.addr,t),sn(e,t)}}function My(s,t){let e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z||e[3]!==t.w)&&(s.uniform4ui(this.addr,t.x,t.y,t.z,t.w),e[0]=t.x,e[1]=t.y,e[2]=t.z,e[3]=t.w);else{if(nn(e,t))return;s.uniform4uiv(this.addr,t),sn(e,t)}}function by(s,t,e){let n=this.cache,i=e.allocateTextureUnit();n[0]!==i&&(s.uniform1i(this.addr,i),n[0]=i);let r;this.type===s.SAMPLER_2D_SHADOW?(wp.compareFunction=bf,r=wp):r=_m,e.setTexture2D(t||r,i)}function Sy(s,t,e){let n=this.cache,i=e.allocateTextureUnit();n[0]!==i&&(s.uniform1i(this.addr,i),n[0]=i),e.setTexture3D(t||Mm,i)}function Ey(s,t,e){let n=this.cache,i=e.allocateTextureUnit();n[0]!==i&&(s.uniform1i(this.addr,i),n[0]=i),e.setTextureCube(t||bm,i)}function Ty(s,t,e){let n=this.cache,i=e.allocateTextureUnit();n[0]!==i&&(s.uniform1i(this.addr,i),n[0]=i),e.setTexture2DArray(t||ym,i)}function wy(s){switch(s){case 5126:return ay;case 35664:return ly;case 35665:return cy;case 35666:return hy;case 35674:return uy;case 35675:return dy;case 35676:return fy;case 5124:case 35670:return py;case 35667:case 35671:return my;case 35668:case 35672:return gy;case 35669:case 35673:return xy;case 5125:return vy;case 36294:return _y;case 36295:return yy;case 36296:return My;case 35678:case 36198:case 36298:case 36306:case 35682:return by;case 35679:case 36299:case 36307:return Sy;case 35680:case 36300:case 36308:case 36293:return Ey;case 36289:case 36303:case 36311:case 36292:return Ty}}function Ay(s,t){s.uniform1fv(this.addr,t)}function Ry(s,t){let e=ho(t,this.size,2);s.uniform2fv(this.addr,e)}function Cy(s,t){let e=ho(t,this.size,3);s.uniform3fv(this.addr,e)}function Py(s,t){let e=ho(t,this.size,4);s.uniform4fv(this.addr,e)}function Iy(s,t){let e=ho(t,this.size,4);s.uniformMatrix2fv(this.addr,!1,e)}function Dy(s,t){let e=ho(t,this.size,9);s.uniformMatrix3fv(this.addr,!1,e)}function Ly(s,t){let e=ho(t,this.size,16);s.uniformMatrix4fv(this.addr,!1,e)}function Uy(s,t){s.uniform1iv(this.addr,t)}function Ny(s,t){s.uniform2iv(this.addr,t)}function Oy(s,t){s.uniform3iv(this.addr,t)}function Fy(s,t){s.uniform4iv(this.addr,t)}function By(s,t){s.uniform1uiv(this.addr,t)}function zy(s,t){s.uniform2uiv(this.addr,t)}function ky(s,t){s.uniform3uiv(this.addr,t)}function Hy(s,t){s.uniform4uiv(this.addr,t)}function Vy(s,t,e){let n=this.cache,i=t.length,r=Dh(e,i);nn(n,r)||(s.uniform1iv(this.addr,r),sn(n,r));for(let o=0;o!==i;++o)e.setTexture2D(t[o]||_m,r[o])}function Gy(s,t,e){let n=this.cache,i=t.length,r=Dh(e,i);nn(n,r)||(s.uniform1iv(this.addr,r),sn(n,r));for(let o=0;o!==i;++o)e.setTexture3D(t[o]||Mm,r[o])}function Wy(s,t,e){let n=this.cache,i=t.length,r=Dh(e,i);nn(n,r)||(s.uniform1iv(this.addr,r),sn(n,r));for(let o=0;o!==i;++o)e.setTextureCube(t[o]||bm,r[o])}function Xy(s,t,e){let n=this.cache,i=t.length,r=Dh(e,i);nn(n,r)||(s.uniform1iv(this.addr,r),sn(n,r));for(let o=0;o!==i;++o)e.setTexture2DArray(t[o]||ym,r[o])}function Yy(s){switch(s){case 5126:return Ay;case 35664:return Ry;case 35665:return Cy;case 35666:return Py;case 35674:return Iy;case 35675:return Dy;case 35676:return Ly;case 5124:case 35670:return Uy;case 35667:case 35671:return Ny;case 35668:case 35672:return Oy;case 35669:case 35673:return Fy;case 5125:return By;case 36294:return zy;case 36295:return ky;case 36296:return Hy;case 35678:case 36198:case 36298:case 36306:case 35682:return Vy;case 35679:case 36299:case 36307:return Gy;case 35680:case 36300:case 36308:case 36293:return Wy;case 36289:case 36303:case 36311:case 36292:return Xy}}var ed=class{constructor(t,e,n){this.id=t,this.addr=n,this.cache=[],this.type=e.type,this.setValue=wy(e.type)}},nd=class{constructor(t,e,n){this.id=t,this.addr=n,this.cache=[],this.type=e.type,this.size=e.size,this.setValue=Yy(e.type)}},id=class{constructor(t){this.id=t,this.seq=[],this.map={}}setValue(t,e,n){let i=this.seq;for(let r=0,o=i.length;r!==o;++r){let a=i[r];a.setValue(t,e[a.id],n)}}},Tu=/(\w+)(\])?(\[|\.)?/g;function Dp(s,t){s.seq.push(t),s.map[t.id]=t}function qy(s,t,e){let n=s.name,i=n.length;for(Tu.lastIndex=0;;){let r=Tu.exec(n),o=Tu.lastIndex,a=r[1],l=r[2]==="]",c=r[3];if(l&&(a=a|0),c===void 0||c==="["&&o+2===i){Dp(e,c===void 0?new ed(a,s,t):new nd(a,s,t));break}else{let u=e.map[a];u===void 0&&(u=new id(a),Dp(e,u)),e=u}}}var Xr=class{constructor(t,e){this.seq=[],this.map={};let n=t.getProgramParameter(e,t.ACTIVE_UNIFORMS);for(let i=0;i<n;++i){let r=t.getActiveUniform(e,i),o=t.getUniformLocation(e,r.name);qy(r,o,this)}}setValue(t,e,n,i){let r=this.map[e];r!==void 0&&r.setValue(t,n,i)}setOptional(t,e,n){let i=e[n];i!==void 0&&this.setValue(t,n,i)}static upload(t,e,n,i){for(let r=0,o=e.length;r!==o;++r){let a=e[r],l=n[a.id];l.needsUpdate!==!1&&a.setValue(t,l.value,i)}}static seqWithValue(t,e){let n=[];for(let i=0,r=t.length;i!==r;++i){let o=t[i];o.id in e&&n.push(o)}return n}};function Lp(s,t,e){let n=s.createShader(t);return s.shaderSource(n,e),s.compileShader(n),n}var Zy=37297,Jy=0;function Ky(s,t){let e=s.split(`
`),n=[],i=Math.max(t-6,0),r=Math.min(t+6,e.length);for(let o=i;o<r;o++){let a=o+1;n.push(`${a===t?">":" "} ${a}: ${e[o]}`)}return n.join(`
`)}var Up=new se;function jy(s){fe._getMatrix(Up,fe.workingColorSpace,s);let t=`mat3( ${Up.elements.map(e=>e.toFixed(4))} )`;switch(fe.getTransfer(s)){case za:return[t,"LinearTransferOETF"];case _e:return[t,"sRGBTransferOETF"];default:return console.warn("THREE.WebGLProgram: Unsupported color space: ",s),[t,"LinearTransferOETF"]}}function Np(s,t,e){let n=s.getShaderParameter(t,s.COMPILE_STATUS),i=s.getShaderInfoLog(t).trim();if(n&&i==="")return"";let r=/ERROR: 0:(\d+)/.exec(i);if(r){let o=parseInt(r[1]);return e.toUpperCase()+`

`+i+`

`+Ky(s.getShaderSource(t),o)}else return i}function Qy(s,t){let e=jy(t);return[`vec4 ${s}( vec4 value ) {`,`	return ${e[1]}( vec4( value.rgb * ${e[0]}, value.a ) );`,"}"].join(`
`)}function $y(s,t){let e;switch(t){case _h:e="Linear";break;case yh:e="Reinhard";break;case Mh:e="Cineon";break;case bh:e="ACESFilmic";break;case Sh:e="AgX";break;case lo:e="Neutral";break;case K0:e="Custom";break;default:console.warn("THREE.WebGLProgram: Unsupported toneMapping:",t),e="Linear"}return"vec3 "+s+"( vec3 color ) { return "+e+"ToneMapping( color ); }"}var gl=new w;function tM(){fe.getLuminanceCoefficients(gl);let s=gl.x.toFixed(4),t=gl.y.toFixed(4),e=gl.z.toFixed(4);return["float luminance( const in vec3 rgb ) {",`	const vec3 weights = vec3( ${s}, ${t}, ${e} );`,"	return dot( weights, rgb );","}"].join(`
`)}function eM(s){return[s.extensionClipCullDistance?"#extension GL_ANGLE_clip_cull_distance : require":"",s.extensionMultiDraw?"#extension GL_ANGLE_multi_draw : require":""].filter(Go).join(`
`)}function nM(s){let t=[];for(let e in s){let n=s[e];n!==!1&&t.push("#define "+e+" "+n)}return t.join(`
`)}function iM(s,t){let e={},n=s.getProgramParameter(t,s.ACTIVE_ATTRIBUTES);for(let i=0;i<n;i++){let r=s.getActiveAttrib(t,i),o=r.name,a=1;r.type===s.FLOAT_MAT2&&(a=2),r.type===s.FLOAT_MAT3&&(a=3),r.type===s.FLOAT_MAT4&&(a=4),e[o]={type:r.type,location:s.getAttribLocation(t,o),locationSize:a}}return e}function Go(s){return s!==""}function Op(s,t){let e=t.numSpotLightShadows+t.numSpotLightMaps-t.numSpotLightShadowsWithMaps;return s.replace(/NUM_DIR_LIGHTS/g,t.numDirLights).replace(/NUM_SPOT_LIGHTS/g,t.numSpotLights).replace(/NUM_SPOT_LIGHT_MAPS/g,t.numSpotLightMaps).replace(/NUM_SPOT_LIGHT_COORDS/g,e).replace(/NUM_RECT_AREA_LIGHTS/g,t.numRectAreaLights).replace(/NUM_POINT_LIGHTS/g,t.numPointLights).replace(/NUM_HEMI_LIGHTS/g,t.numHemiLights).replace(/NUM_DIR_LIGHT_SHADOWS/g,t.numDirLightShadows).replace(/NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS/g,t.numSpotLightShadowsWithMaps).replace(/NUM_SPOT_LIGHT_SHADOWS/g,t.numSpotLightShadows).replace(/NUM_POINT_LIGHT_SHADOWS/g,t.numPointLightShadows)}function Fp(s,t){return s.replace(/NUM_CLIPPING_PLANES/g,t.numClippingPlanes).replace(/UNION_CLIPPING_PLANES/g,t.numClippingPlanes-t.numClipIntersection)}var sM=/^[ \t]*#include +<([\w\d./]+)>/gm;function sd(s){return s.replace(sM,oM)}var rM=new Map;function oM(s,t){let e=ae[t];if(e===void 0){let n=rM.get(t);if(n!==void 0)e=ae[n],console.warn('THREE.WebGLRenderer: Shader chunk "%s" has been deprecated. Use "%s" instead.',t,n);else throw new Error("Can not resolve #include <"+t+">")}return sd(e)}var aM=/#pragma unroll_loop_start\s+for\s*\(\s*int\s+i\s*=\s*(\d+)\s*;\s*i\s*<\s*(\d+)\s*;\s*i\s*\+\+\s*\)\s*{([\s\S]+?)}\s+#pragma unroll_loop_end/g;function Bp(s){return s.replace(aM,lM)}function lM(s,t,e,n){let i="";for(let r=parseInt(t);r<parseInt(e);r++)i+=n.replace(/\[\s*i\s*\]/g,"[ "+r+" ]").replace(/UNROLLED_LOOP_INDEX/g,r);return i}function zp(s){let t=`precision ${s.precision} float;
	precision ${s.precision} int;
	precision ${s.precision} sampler2D;
	precision ${s.precision} samplerCube;
	precision ${s.precision} sampler3D;
	precision ${s.precision} sampler2DArray;
	precision ${s.precision} sampler2DShadow;
	precision ${s.precision} samplerCubeShadow;
	precision ${s.precision} sampler2DArrayShadow;
	precision ${s.precision} isampler2D;
	precision ${s.precision} isampler3D;
	precision ${s.precision} isamplerCube;
	precision ${s.precision} isampler2DArray;
	precision ${s.precision} usampler2D;
	precision ${s.precision} usampler3D;
	precision ${s.precision} usamplerCube;
	precision ${s.precision} usampler2DArray;
	`;return s.precision==="highp"?t+=`
#define HIGH_PRECISION`:s.precision==="mediump"?t+=`
#define MEDIUM_PRECISION`:s.precision==="lowp"&&(t+=`
#define LOW_PRECISION`),t}function cM(s){let t="SHADOWMAP_TYPE_BASIC";return s.shadowMapType===hf?t="SHADOWMAP_TYPE_PCF":s.shadowMapType===vh?t="SHADOWMAP_TYPE_PCF_SOFT":s.shadowMapType===ui&&(t="SHADOWMAP_TYPE_VSM"),t}function hM(s){let t="ENVMAP_TYPE_CUBE";if(s.envMap)switch(s.envMapMode){case Vi:case xs:t="ENVMAP_TYPE_CUBE";break;case co:t="ENVMAP_TYPE_CUBE_UV";break}return t}function uM(s){let t="ENVMAP_MODE_REFLECTION";return s.envMap&&s.envMapMode===xs&&(t="ENVMAP_MODE_REFRACTION"),t}function dM(s){let t="ENVMAP_BLENDING_NONE";if(s.envMap)switch(s.combine){case Fa:t="ENVMAP_BLENDING_MULTIPLY";break;case Z0:t="ENVMAP_BLENDING_MIX";break;case J0:t="ENVMAP_BLENDING_ADD";break}return t}function fM(s){let t=s.envMapCubeUVHeight;if(t===null)return null;let e=Math.log2(t)-2,n=1/t;return{texelWidth:1/(3*Math.max(Math.pow(2,e),112)),texelHeight:n,maxMip:e}}function pM(s,t,e,n){let i=s.getContext(),r=e.defines,o=e.vertexShader,a=e.fragmentShader,l=cM(e),c=hM(e),h=uM(e),u=dM(e),d=fM(e),f=eM(e),m=nM(r),x=i.createProgram(),g,p,y=e.glslVersion?"#version "+e.glslVersion+`
`:"";e.isRawShaderMaterial?(g=["#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,m].filter(Go).join(`
`),g.length>0&&(g+=`
`),p=["#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,m].filter(Go).join(`
`),p.length>0&&(p+=`
`)):(g=[zp(e),"#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,m,e.extensionClipCullDistance?"#define USE_CLIP_DISTANCE":"",e.batching?"#define USE_BATCHING":"",e.batchingColor?"#define USE_BATCHING_COLOR":"",e.instancing?"#define USE_INSTANCING":"",e.instancingColor?"#define USE_INSTANCING_COLOR":"",e.instancingMorph?"#define USE_INSTANCING_MORPH":"",e.useFog&&e.fog?"#define USE_FOG":"",e.useFog&&e.fogExp2?"#define FOG_EXP2":"",e.map?"#define USE_MAP":"",e.envMap?"#define USE_ENVMAP":"",e.envMap?"#define "+h:"",e.lightMap?"#define USE_LIGHTMAP":"",e.aoMap?"#define USE_AOMAP":"",e.bumpMap?"#define USE_BUMPMAP":"",e.normalMap?"#define USE_NORMALMAP":"",e.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",e.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",e.displacementMap?"#define USE_DISPLACEMENTMAP":"",e.emissiveMap?"#define USE_EMISSIVEMAP":"",e.anisotropy?"#define USE_ANISOTROPY":"",e.anisotropyMap?"#define USE_ANISOTROPYMAP":"",e.clearcoatMap?"#define USE_CLEARCOATMAP":"",e.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",e.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",e.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",e.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",e.specularMap?"#define USE_SPECULARMAP":"",e.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",e.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",e.roughnessMap?"#define USE_ROUGHNESSMAP":"",e.metalnessMap?"#define USE_METALNESSMAP":"",e.alphaMap?"#define USE_ALPHAMAP":"",e.alphaHash?"#define USE_ALPHAHASH":"",e.transmission?"#define USE_TRANSMISSION":"",e.transmissionMap?"#define USE_TRANSMISSIONMAP":"",e.thicknessMap?"#define USE_THICKNESSMAP":"",e.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",e.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",e.mapUv?"#define MAP_UV "+e.mapUv:"",e.alphaMapUv?"#define ALPHAMAP_UV "+e.alphaMapUv:"",e.lightMapUv?"#define LIGHTMAP_UV "+e.lightMapUv:"",e.aoMapUv?"#define AOMAP_UV "+e.aoMapUv:"",e.emissiveMapUv?"#define EMISSIVEMAP_UV "+e.emissiveMapUv:"",e.bumpMapUv?"#define BUMPMAP_UV "+e.bumpMapUv:"",e.normalMapUv?"#define NORMALMAP_UV "+e.normalMapUv:"",e.displacementMapUv?"#define DISPLACEMENTMAP_UV "+e.displacementMapUv:"",e.metalnessMapUv?"#define METALNESSMAP_UV "+e.metalnessMapUv:"",e.roughnessMapUv?"#define ROUGHNESSMAP_UV "+e.roughnessMapUv:"",e.anisotropyMapUv?"#define ANISOTROPYMAP_UV "+e.anisotropyMapUv:"",e.clearcoatMapUv?"#define CLEARCOATMAP_UV "+e.clearcoatMapUv:"",e.clearcoatNormalMapUv?"#define CLEARCOAT_NORMALMAP_UV "+e.clearcoatNormalMapUv:"",e.clearcoatRoughnessMapUv?"#define CLEARCOAT_ROUGHNESSMAP_UV "+e.clearcoatRoughnessMapUv:"",e.iridescenceMapUv?"#define IRIDESCENCEMAP_UV "+e.iridescenceMapUv:"",e.iridescenceThicknessMapUv?"#define IRIDESCENCE_THICKNESSMAP_UV "+e.iridescenceThicknessMapUv:"",e.sheenColorMapUv?"#define SHEEN_COLORMAP_UV "+e.sheenColorMapUv:"",e.sheenRoughnessMapUv?"#define SHEEN_ROUGHNESSMAP_UV "+e.sheenRoughnessMapUv:"",e.specularMapUv?"#define SPECULARMAP_UV "+e.specularMapUv:"",e.specularColorMapUv?"#define SPECULAR_COLORMAP_UV "+e.specularColorMapUv:"",e.specularIntensityMapUv?"#define SPECULAR_INTENSITYMAP_UV "+e.specularIntensityMapUv:"",e.transmissionMapUv?"#define TRANSMISSIONMAP_UV "+e.transmissionMapUv:"",e.thicknessMapUv?"#define THICKNESSMAP_UV "+e.thicknessMapUv:"",e.vertexTangents&&e.flatShading===!1?"#define USE_TANGENT":"",e.vertexColors?"#define USE_COLOR":"",e.vertexAlphas?"#define USE_COLOR_ALPHA":"",e.vertexUv1s?"#define USE_UV1":"",e.vertexUv2s?"#define USE_UV2":"",e.vertexUv3s?"#define USE_UV3":"",e.pointsUvs?"#define USE_POINTS_UV":"",e.flatShading?"#define FLAT_SHADED":"",e.skinning?"#define USE_SKINNING":"",e.morphTargets?"#define USE_MORPHTARGETS":"",e.morphNormals&&e.flatShading===!1?"#define USE_MORPHNORMALS":"",e.morphColors?"#define USE_MORPHCOLORS":"",e.morphTargetsCount>0?"#define MORPHTARGETS_TEXTURE_STRIDE "+e.morphTextureStride:"",e.morphTargetsCount>0?"#define MORPHTARGETS_COUNT "+e.morphTargetsCount:"",e.doubleSided?"#define DOUBLE_SIDED":"",e.flipSided?"#define FLIP_SIDED":"",e.shadowMapEnabled?"#define USE_SHADOWMAP":"",e.shadowMapEnabled?"#define "+l:"",e.sizeAttenuation?"#define USE_SIZEATTENUATION":"",e.numLightProbes>0?"#define USE_LIGHT_PROBES":"",e.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",e.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 modelMatrix;","uniform mat4 modelViewMatrix;","uniform mat4 projectionMatrix;","uniform mat4 viewMatrix;","uniform mat3 normalMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;","#ifdef USE_INSTANCING","	attribute mat4 instanceMatrix;","#endif","#ifdef USE_INSTANCING_COLOR","	attribute vec3 instanceColor;","#endif","#ifdef USE_INSTANCING_MORPH","	uniform sampler2D morphTexture;","#endif","attribute vec3 position;","attribute vec3 normal;","attribute vec2 uv;","#ifdef USE_UV1","	attribute vec2 uv1;","#endif","#ifdef USE_UV2","	attribute vec2 uv2;","#endif","#ifdef USE_UV3","	attribute vec2 uv3;","#endif","#ifdef USE_TANGENT","	attribute vec4 tangent;","#endif","#if defined( USE_COLOR_ALPHA )","	attribute vec4 color;","#elif defined( USE_COLOR )","	attribute vec3 color;","#endif","#ifdef USE_SKINNING","	attribute vec4 skinIndex;","	attribute vec4 skinWeight;","#endif",`
`].filter(Go).join(`
`),p=[zp(e),"#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,m,e.useFog&&e.fog?"#define USE_FOG":"",e.useFog&&e.fogExp2?"#define FOG_EXP2":"",e.alphaToCoverage?"#define ALPHA_TO_COVERAGE":"",e.map?"#define USE_MAP":"",e.matcap?"#define USE_MATCAP":"",e.envMap?"#define USE_ENVMAP":"",e.envMap?"#define "+c:"",e.envMap?"#define "+h:"",e.envMap?"#define "+u:"",d?"#define CUBEUV_TEXEL_WIDTH "+d.texelWidth:"",d?"#define CUBEUV_TEXEL_HEIGHT "+d.texelHeight:"",d?"#define CUBEUV_MAX_MIP "+d.maxMip+".0":"",e.lightMap?"#define USE_LIGHTMAP":"",e.aoMap?"#define USE_AOMAP":"",e.bumpMap?"#define USE_BUMPMAP":"",e.normalMap?"#define USE_NORMALMAP":"",e.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",e.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",e.emissiveMap?"#define USE_EMISSIVEMAP":"",e.anisotropy?"#define USE_ANISOTROPY":"",e.anisotropyMap?"#define USE_ANISOTROPYMAP":"",e.clearcoat?"#define USE_CLEARCOAT":"",e.clearcoatMap?"#define USE_CLEARCOATMAP":"",e.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",e.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",e.dispersion?"#define USE_DISPERSION":"",e.iridescence?"#define USE_IRIDESCENCE":"",e.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",e.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",e.specularMap?"#define USE_SPECULARMAP":"",e.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",e.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",e.roughnessMap?"#define USE_ROUGHNESSMAP":"",e.metalnessMap?"#define USE_METALNESSMAP":"",e.alphaMap?"#define USE_ALPHAMAP":"",e.alphaTest?"#define USE_ALPHATEST":"",e.alphaHash?"#define USE_ALPHAHASH":"",e.sheen?"#define USE_SHEEN":"",e.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",e.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",e.transmission?"#define USE_TRANSMISSION":"",e.transmissionMap?"#define USE_TRANSMISSIONMAP":"",e.thicknessMap?"#define USE_THICKNESSMAP":"",e.vertexTangents&&e.flatShading===!1?"#define USE_TANGENT":"",e.vertexColors||e.instancingColor||e.batchingColor?"#define USE_COLOR":"",e.vertexAlphas?"#define USE_COLOR_ALPHA":"",e.vertexUv1s?"#define USE_UV1":"",e.vertexUv2s?"#define USE_UV2":"",e.vertexUv3s?"#define USE_UV3":"",e.pointsUvs?"#define USE_POINTS_UV":"",e.gradientMap?"#define USE_GRADIENTMAP":"",e.flatShading?"#define FLAT_SHADED":"",e.doubleSided?"#define DOUBLE_SIDED":"",e.flipSided?"#define FLIP_SIDED":"",e.shadowMapEnabled?"#define USE_SHADOWMAP":"",e.shadowMapEnabled?"#define "+l:"",e.premultipliedAlpha?"#define PREMULTIPLIED_ALPHA":"",e.numLightProbes>0?"#define USE_LIGHT_PROBES":"",e.decodeVideoTexture?"#define DECODE_VIDEO_TEXTURE":"",e.decodeVideoTextureEmissive?"#define DECODE_VIDEO_TEXTURE_EMISSIVE":"",e.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",e.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 viewMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;",e.toneMapping!==ki?"#define TONE_MAPPING":"",e.toneMapping!==ki?ae.tonemapping_pars_fragment:"",e.toneMapping!==ki?$y("toneMapping",e.toneMapping):"",e.dithering?"#define DITHERING":"",e.opaque?"#define OPAQUE":"",ae.colorspace_pars_fragment,Qy("linearToOutputTexel",e.outputColorSpace),tM(),e.useDepthPacking?"#define DEPTH_PACKING "+e.depthPacking:"",`
`].filter(Go).join(`
`)),o=sd(o),o=Op(o,e),o=Fp(o,e),a=sd(a),a=Op(a,e),a=Fp(a,e),o=Bp(o),a=Bp(a),e.isRawShaderMaterial!==!0&&(y=`#version 300 es
`,g=[f,"#define attribute in","#define varying out","#define texture2D texture"].join(`
`)+`
`+g,p=["#define varying in",e.glslVersion===Yu?"":"layout(location = 0) out highp vec4 pc_fragColor;",e.glslVersion===Yu?"":"#define gl_FragColor pc_fragColor","#define gl_FragDepthEXT gl_FragDepth","#define texture2D texture","#define textureCube texture","#define texture2DProj textureProj","#define texture2DLodEXT textureLod","#define texture2DProjLodEXT textureProjLod","#define textureCubeLodEXT textureLod","#define texture2DGradEXT textureGrad","#define texture2DProjGradEXT textureProjGrad","#define textureCubeGradEXT textureGrad"].join(`
`)+`
`+p);let _=y+g+o,v=y+p+a,R=Lp(i,i.VERTEX_SHADER,_),E=Lp(i,i.FRAGMENT_SHADER,v);i.attachShader(x,R),i.attachShader(x,E),e.index0AttributeName!==void 0?i.bindAttribLocation(x,0,e.index0AttributeName):e.morphTargets===!0&&i.bindAttribLocation(x,0,"position"),i.linkProgram(x);function A(D){if(s.debug.checkShaderErrors){let V=i.getProgramInfoLog(x).trim(),F=i.getShaderInfoLog(R).trim(),K=i.getShaderInfoLog(E).trim(),$=!0,U=!0;if(i.getProgramParameter(x,i.LINK_STATUS)===!1)if($=!1,typeof s.debug.onShaderError=="function")s.debug.onShaderError(i,x,R,E);else{let B=Np(i,R,"vertex"),L=Np(i,E,"fragment");console.error("THREE.WebGLProgram: Shader Error "+i.getError()+" - VALIDATE_STATUS "+i.getProgramParameter(x,i.VALIDATE_STATUS)+`

Material Name: `+D.name+`
Material Type: `+D.type+`

Program Info Log: `+V+`
`+B+`
`+L)}else V!==""?console.warn("THREE.WebGLProgram: Program Info Log:",V):(F===""||K==="")&&(U=!1);U&&(D.diagnostics={runnable:$,programLog:V,vertexShader:{log:F,prefix:g},fragmentShader:{log:K,prefix:p}})}i.deleteShader(R),i.deleteShader(E),C=new Xr(i,x),S=iM(i,x)}let C;this.getUniforms=function(){return C===void 0&&A(this),C};let S;this.getAttributes=function(){return S===void 0&&A(this),S};let M=e.rendererExtensionParallelShaderCompile===!1;return this.isReady=function(){return M===!1&&(M=i.getProgramParameter(x,Zy)),M},this.destroy=function(){n.releaseStatesOfProgram(this),i.deleteProgram(x),this.program=void 0},this.type=e.shaderType,this.name=e.shaderName,this.id=Jy++,this.cacheKey=t,this.usedTimes=1,this.program=x,this.vertexShader=R,this.fragmentShader=E,this}var mM=0,rd=class{constructor(){this.shaderCache=new Map,this.materialCache=new Map}update(t){let e=t.vertexShader,n=t.fragmentShader,i=this._getShaderStage(e),r=this._getShaderStage(n),o=this._getShaderCacheForMaterial(t);return o.has(i)===!1&&(o.add(i),i.usedTimes++),o.has(r)===!1&&(o.add(r),r.usedTimes++),this}remove(t){let e=this.materialCache.get(t);for(let n of e)n.usedTimes--,n.usedTimes===0&&this.shaderCache.delete(n.code);return this.materialCache.delete(t),this}getVertexShaderID(t){return this._getShaderStage(t.vertexShader).id}getFragmentShaderID(t){return this._getShaderStage(t.fragmentShader).id}dispose(){this.shaderCache.clear(),this.materialCache.clear()}_getShaderCacheForMaterial(t){let e=this.materialCache,n=e.get(t);return n===void 0&&(n=new Set,e.set(t,n)),n}_getShaderStage(t){let e=this.shaderCache,n=e.get(t);return n===void 0&&(n=new od(t),e.set(t,n)),n}},od=class{constructor(t){this.id=mM++,this.code=t,this.usedTimes=0}};function gM(s,t,e,n,i,r,o){let a=new Kr,l=new rd,c=new Set,h=[],u=i.logarithmicDepthBuffer,d=i.vertexTextures,f=i.precision,m={MeshDepthMaterial:"depth",MeshDistanceMaterial:"distanceRGBA",MeshNormalMaterial:"normal",MeshBasicMaterial:"basic",MeshLambertMaterial:"lambert",MeshPhongMaterial:"phong",MeshToonMaterial:"toon",MeshStandardMaterial:"physical",MeshPhysicalMaterial:"physical",MeshMatcapMaterial:"matcap",LineBasicMaterial:"basic",LineDashedMaterial:"dashed",PointsMaterial:"points",ShadowMaterial:"shadow",SpriteMaterial:"sprite"};function x(S){return c.add(S),S===0?"uv":`uv${S}`}function g(S,M,D,V,F){let K=V.fog,$=F.geometry,U=S.isMeshStandardMaterial?V.environment:null,B=(S.isMeshStandardMaterial?e:t).get(S.envMap||U),L=B&&B.mapping===co?B.image.height:null,J=m[S.type];S.precision!==null&&(f=i.getMaxPrecision(S.precision),f!==S.precision&&console.warn("THREE.WebGLProgram.getParameters:",S.precision,"not supported, using",f,"instead."));let st=$.morphAttributes.position||$.morphAttributes.normal||$.morphAttributes.color,j=st!==void 0?st.length:0,dt=0;$.morphAttributes.position!==void 0&&(dt=1),$.morphAttributes.normal!==void 0&&(dt=2),$.morphAttributes.color!==void 0&&(dt=3);let _t,q,at,mt;if(J){let ve=ii[J];_t=ve.vertexShader,q=ve.fragmentShader}else _t=S.vertexShader,q=S.fragmentShader,l.update(S),at=l.getVertexShaderID(S),mt=l.getFragmentShaderID(S);let ct=s.getRenderTarget(),yt=s.state.buffers.depth.getReversed(),Q=F.isInstancedMesh===!0,St=F.isBatchedMesh===!0,ft=!!S.map,G=!!S.matcap,Y=!!B,P=!!S.aoMap,ht=!!S.lightMap,tt=!!S.bumpMap,ut=!!S.normalMap,rt=!!S.displacementMap,It=!!S.emissiveMap,Et=!!S.metalnessMap,I=!!S.roughnessMap,T=S.anisotropy>0,Z=S.clearcoat>0,et=S.dispersion>0,pt=S.iridescence>0,lt=S.sheen>0,Nt=S.transmission>0,Rt=T&&!!S.anisotropyMap,Lt=Z&&!!S.clearcoatMap,Kt=Z&&!!S.clearcoatNormalMap,vt=Z&&!!S.clearcoatRoughnessMap,Ot=pt&&!!S.iridescenceMap,Jt=pt&&!!S.iridescenceThicknessMap,jt=lt&&!!S.sheenColorMap,Vt=lt&&!!S.sheenRoughnessMap,he=!!S.specularMap,Qt=!!S.specularColorMap,ue=!!S.specularIntensityMap,H=Nt&&!!S.transmissionMap,wt=Nt&&!!S.thicknessMap,it=!!S.gradientMap,gt=!!S.alphaMap,Ft=S.alphaTest>0,Bt=!!S.alphaHash,ne=!!S.extensions,Ie=ki;S.toneMapped&&(ct===null||ct.isXRRenderTarget===!0)&&(Ie=s.toneMapping);let Re={shaderID:J,shaderType:S.type,shaderName:S.name,vertexShader:_t,fragmentShader:q,defines:S.defines,customVertexShaderID:at,customFragmentShaderID:mt,isRawShaderMaterial:S.isRawShaderMaterial===!0,glslVersion:S.glslVersion,precision:f,batching:St,batchingColor:St&&F._colorsTexture!==null,instancing:Q,instancingColor:Q&&F.instanceColor!==null,instancingMorph:Q&&F.morphTexture!==null,supportsVertexTextures:d,outputColorSpace:ct===null?s.outputColorSpace:ct.isXRRenderTarget===!0?ct.texture.colorSpace:Qi,alphaToCoverage:!!S.alphaToCoverage,map:ft,matcap:G,envMap:Y,envMapMode:Y&&B.mapping,envMapCubeUVHeight:L,aoMap:P,lightMap:ht,bumpMap:tt,normalMap:ut,displacementMap:d&&rt,emissiveMap:It,normalMapObjectSpace:ut&&S.normalMapType===om,normalMapTangentSpace:ut&&S.normalMapType===Ts,metalnessMap:Et,roughnessMap:I,anisotropy:T,anisotropyMap:Rt,clearcoat:Z,clearcoatMap:Lt,clearcoatNormalMap:Kt,clearcoatRoughnessMap:vt,dispersion:et,iridescence:pt,iridescenceMap:Ot,iridescenceThicknessMap:Jt,sheen:lt,sheenColorMap:jt,sheenRoughnessMap:Vt,specularMap:he,specularColorMap:Qt,specularIntensityMap:ue,transmission:Nt,transmissionMap:H,thicknessMap:wt,gradientMap:it,opaque:S.transparent===!1&&S.blending===Ks&&S.alphaToCoverage===!1,alphaMap:gt,alphaTest:Ft,alphaHash:Bt,combine:S.combine,mapUv:ft&&x(S.map.channel),aoMapUv:P&&x(S.aoMap.channel),lightMapUv:ht&&x(S.lightMap.channel),bumpMapUv:tt&&x(S.bumpMap.channel),normalMapUv:ut&&x(S.normalMap.channel),displacementMapUv:rt&&x(S.displacementMap.channel),emissiveMapUv:It&&x(S.emissiveMap.channel),metalnessMapUv:Et&&x(S.metalnessMap.channel),roughnessMapUv:I&&x(S.roughnessMap.channel),anisotropyMapUv:Rt&&x(S.anisotropyMap.channel),clearcoatMapUv:Lt&&x(S.clearcoatMap.channel),clearcoatNormalMapUv:Kt&&x(S.clearcoatNormalMap.channel),clearcoatRoughnessMapUv:vt&&x(S.clearcoatRoughnessMap.channel),iridescenceMapUv:Ot&&x(S.iridescenceMap.channel),iridescenceThicknessMapUv:Jt&&x(S.iridescenceThicknessMap.channel),sheenColorMapUv:jt&&x(S.sheenColorMap.channel),sheenRoughnessMapUv:Vt&&x(S.sheenRoughnessMap.channel),specularMapUv:he&&x(S.specularMap.channel),specularColorMapUv:Qt&&x(S.specularColorMap.channel),specularIntensityMapUv:ue&&x(S.specularIntensityMap.channel),transmissionMapUv:H&&x(S.transmissionMap.channel),thicknessMapUv:wt&&x(S.thicknessMap.channel),alphaMapUv:gt&&x(S.alphaMap.channel),vertexTangents:!!$.attributes.tangent&&(ut||T),vertexColors:S.vertexColors,vertexAlphas:S.vertexColors===!0&&!!$.attributes.color&&$.attributes.color.itemSize===4,pointsUvs:F.isPoints===!0&&!!$.attributes.uv&&(ft||gt),fog:!!K,useFog:S.fog===!0,fogExp2:!!K&&K.isFogExp2,flatShading:S.flatShading===!0,sizeAttenuation:S.sizeAttenuation===!0,logarithmicDepthBuffer:u,reverseDepthBuffer:yt,skinning:F.isSkinnedMesh===!0,morphTargets:$.morphAttributes.position!==void 0,morphNormals:$.morphAttributes.normal!==void 0,morphColors:$.morphAttributes.color!==void 0,morphTargetsCount:j,morphTextureStride:dt,numDirLights:M.directional.length,numPointLights:M.point.length,numSpotLights:M.spot.length,numSpotLightMaps:M.spotLightMap.length,numRectAreaLights:M.rectArea.length,numHemiLights:M.hemi.length,numDirLightShadows:M.directionalShadowMap.length,numPointLightShadows:M.pointShadowMap.length,numSpotLightShadows:M.spotShadowMap.length,numSpotLightShadowsWithMaps:M.numSpotLightShadowsWithMaps,numLightProbes:M.numLightProbes,numClippingPlanes:o.numPlanes,numClipIntersection:o.numIntersection,dithering:S.dithering,shadowMapEnabled:s.shadowMap.enabled&&D.length>0,shadowMapType:s.shadowMap.type,toneMapping:Ie,decodeVideoTexture:ft&&S.map.isVideoTexture===!0&&fe.getTransfer(S.map.colorSpace)===_e,decodeVideoTextureEmissive:It&&S.emissiveMap.isVideoTexture===!0&&fe.getTransfer(S.emissiveMap.colorSpace)===_e,premultipliedAlpha:S.premultipliedAlpha,doubleSided:S.side===tn,flipSided:S.side===hn,useDepthPacking:S.depthPacking>=0,depthPacking:S.depthPacking||0,index0AttributeName:S.index0AttributeName,extensionClipCullDistance:ne&&S.extensions.clipCullDistance===!0&&n.has("WEBGL_clip_cull_distance"),extensionMultiDraw:(ne&&S.extensions.multiDraw===!0||St)&&n.has("WEBGL_multi_draw"),rendererExtensionParallelShaderCompile:n.has("KHR_parallel_shader_compile"),customProgramCacheKey:S.customProgramCacheKey()};return Re.vertexUv1s=c.has(1),Re.vertexUv2s=c.has(2),Re.vertexUv3s=c.has(3),c.clear(),Re}function p(S){let M=[];if(S.shaderID?M.push(S.shaderID):(M.push(S.customVertexShaderID),M.push(S.customFragmentShaderID)),S.defines!==void 0)for(let D in S.defines)M.push(D),M.push(S.defines[D]);return S.isRawShaderMaterial===!1&&(y(M,S),_(M,S),M.push(s.outputColorSpace)),M.push(S.customProgramCacheKey),M.join()}function y(S,M){S.push(M.precision),S.push(M.outputColorSpace),S.push(M.envMapMode),S.push(M.envMapCubeUVHeight),S.push(M.mapUv),S.push(M.alphaMapUv),S.push(M.lightMapUv),S.push(M.aoMapUv),S.push(M.bumpMapUv),S.push(M.normalMapUv),S.push(M.displacementMapUv),S.push(M.emissiveMapUv),S.push(M.metalnessMapUv),S.push(M.roughnessMapUv),S.push(M.anisotropyMapUv),S.push(M.clearcoatMapUv),S.push(M.clearcoatNormalMapUv),S.push(M.clearcoatRoughnessMapUv),S.push(M.iridescenceMapUv),S.push(M.iridescenceThicknessMapUv),S.push(M.sheenColorMapUv),S.push(M.sheenRoughnessMapUv),S.push(M.specularMapUv),S.push(M.specularColorMapUv),S.push(M.specularIntensityMapUv),S.push(M.transmissionMapUv),S.push(M.thicknessMapUv),S.push(M.combine),S.push(M.fogExp2),S.push(M.sizeAttenuation),S.push(M.morphTargetsCount),S.push(M.morphAttributeCount),S.push(M.numDirLights),S.push(M.numPointLights),S.push(M.numSpotLights),S.push(M.numSpotLightMaps),S.push(M.numHemiLights),S.push(M.numRectAreaLights),S.push(M.numDirLightShadows),S.push(M.numPointLightShadows),S.push(M.numSpotLightShadows),S.push(M.numSpotLightShadowsWithMaps),S.push(M.numLightProbes),S.push(M.shadowMapType),S.push(M.toneMapping),S.push(M.numClippingPlanes),S.push(M.numClipIntersection),S.push(M.depthPacking)}function _(S,M){a.disableAll(),M.supportsVertexTextures&&a.enable(0),M.instancing&&a.enable(1),M.instancingColor&&a.enable(2),M.instancingMorph&&a.enable(3),M.matcap&&a.enable(4),M.envMap&&a.enable(5),M.normalMapObjectSpace&&a.enable(6),M.normalMapTangentSpace&&a.enable(7),M.clearcoat&&a.enable(8),M.iridescence&&a.enable(9),M.alphaTest&&a.enable(10),M.vertexColors&&a.enable(11),M.vertexAlphas&&a.enable(12),M.vertexUv1s&&a.enable(13),M.vertexUv2s&&a.enable(14),M.vertexUv3s&&a.enable(15),M.vertexTangents&&a.enable(16),M.anisotropy&&a.enable(17),M.alphaHash&&a.enable(18),M.batching&&a.enable(19),M.dispersion&&a.enable(20),M.batchingColor&&a.enable(21),S.push(a.mask),a.disableAll(),M.fog&&a.enable(0),M.useFog&&a.enable(1),M.flatShading&&a.enable(2),M.logarithmicDepthBuffer&&a.enable(3),M.reverseDepthBuffer&&a.enable(4),M.skinning&&a.enable(5),M.morphTargets&&a.enable(6),M.morphNormals&&a.enable(7),M.morphColors&&a.enable(8),M.premultipliedAlpha&&a.enable(9),M.shadowMapEnabled&&a.enable(10),M.doubleSided&&a.enable(11),M.flipSided&&a.enable(12),M.useDepthPacking&&a.enable(13),M.dithering&&a.enable(14),M.transmission&&a.enable(15),M.sheen&&a.enable(16),M.opaque&&a.enable(17),M.pointsUvs&&a.enable(18),M.decodeVideoTexture&&a.enable(19),M.decodeVideoTextureEmissive&&a.enable(20),M.alphaToCoverage&&a.enable(21),S.push(a.mask)}function v(S){let M=m[S.type],D;if(M){let V=ii[M];D=En.clone(V.uniforms)}else D=S.uniforms;return D}function R(S,M){let D;for(let V=0,F=h.length;V<F;V++){let K=h[V];if(K.cacheKey===M){D=K,++D.usedTimes;break}}return D===void 0&&(D=new pM(s,M,S,r),h.push(D)),D}function E(S){if(--S.usedTimes===0){let M=h.indexOf(S);h[M]=h[h.length-1],h.pop(),S.destroy()}}function A(S){l.remove(S)}function C(){l.dispose()}return{getParameters:g,getProgramCacheKey:p,getUniforms:v,acquireProgram:R,releaseProgram:E,releaseShaderCache:A,programs:h,dispose:C}}function xM(){let s=new WeakMap;function t(o){return s.has(o)}function e(o){let a=s.get(o);return a===void 0&&(a={},s.set(o,a)),a}function n(o){s.delete(o)}function i(o,a,l){s.get(o)[a]=l}function r(){s=new WeakMap}return{has:t,get:e,remove:n,update:i,dispose:r}}function vM(s,t){return s.groupOrder!==t.groupOrder?s.groupOrder-t.groupOrder:s.renderOrder!==t.renderOrder?s.renderOrder-t.renderOrder:s.material.id!==t.material.id?s.material.id-t.material.id:s.z!==t.z?s.z-t.z:s.id-t.id}function kp(s,t){return s.groupOrder!==t.groupOrder?s.groupOrder-t.groupOrder:s.renderOrder!==t.renderOrder?s.renderOrder-t.renderOrder:s.z!==t.z?t.z-s.z:s.id-t.id}function Hp(){let s=[],t=0,e=[],n=[],i=[];function r(){t=0,e.length=0,n.length=0,i.length=0}function o(u,d,f,m,x,g){let p=s[t];return p===void 0?(p={id:u.id,object:u,geometry:d,material:f,groupOrder:m,renderOrder:u.renderOrder,z:x,group:g},s[t]=p):(p.id=u.id,p.object=u,p.geometry=d,p.material=f,p.groupOrder=m,p.renderOrder=u.renderOrder,p.z=x,p.group=g),t++,p}function a(u,d,f,m,x,g){let p=o(u,d,f,m,x,g);f.transmission>0?n.push(p):f.transparent===!0?i.push(p):e.push(p)}function l(u,d,f,m,x,g){let p=o(u,d,f,m,x,g);f.transmission>0?n.unshift(p):f.transparent===!0?i.unshift(p):e.unshift(p)}function c(u,d){e.length>1&&e.sort(u||vM),n.length>1&&n.sort(d||kp),i.length>1&&i.sort(d||kp)}function h(){for(let u=t,d=s.length;u<d;u++){let f=s[u];if(f.id===null)break;f.id=null,f.object=null,f.geometry=null,f.material=null,f.group=null}}return{opaque:e,transmissive:n,transparent:i,init:r,push:a,unshift:l,finish:h,sort:c}}function _M(){let s=new WeakMap;function t(n,i){let r=s.get(n),o;return r===void 0?(o=new Hp,s.set(n,[o])):i>=r.length?(o=new Hp,r.push(o)):o=r[i],o}function e(){s=new WeakMap}return{get:t,dispose:e}}function yM(){let s={};return{get:function(t){if(s[t.id]!==void 0)return s[t.id];let e;switch(t.type){case"DirectionalLight":e={direction:new w,color:new Mt};break;case"SpotLight":e={position:new w,direction:new w,color:new Mt,distance:0,coneCos:0,penumbraCos:0,decay:0};break;case"PointLight":e={position:new w,color:new Mt,distance:0,decay:0};break;case"HemisphereLight":e={direction:new w,skyColor:new Mt,groundColor:new Mt};break;case"RectAreaLight":e={color:new Mt,position:new w,halfWidth:new w,halfHeight:new w};break}return s[t.id]=e,e}}}function MM(){let s={};return{get:function(t){if(s[t.id]!==void 0)return s[t.id];let e;switch(t.type){case"DirectionalLight":e={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new nt};break;case"SpotLight":e={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new nt};break;case"PointLight":e={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new nt,shadowCameraNear:1,shadowCameraFar:1e3};break}return s[t.id]=e,e}}}var bM=0;function SM(s,t){return(t.castShadow?2:0)-(s.castShadow?2:0)+(t.map?1:0)-(s.map?1:0)}function EM(s){let t=new yM,e=MM(),n={version:0,hash:{directionalLength:-1,pointLength:-1,spotLength:-1,rectAreaLength:-1,hemiLength:-1,numDirectionalShadows:-1,numPointShadows:-1,numSpotShadows:-1,numSpotMaps:-1,numLightProbes:-1},ambient:[0,0,0],probe:[],directional:[],directionalShadow:[],directionalShadowMap:[],directionalShadowMatrix:[],spot:[],spotLightMap:[],spotShadow:[],spotShadowMap:[],spotLightMatrix:[],rectArea:[],rectAreaLTC1:null,rectAreaLTC2:null,point:[],pointShadow:[],pointShadowMap:[],pointShadowMatrix:[],hemi:[],numSpotLightShadowsWithMaps:0,numLightProbes:0};for(let c=0;c<9;c++)n.probe.push(new w);let i=new w,r=new Xt,o=new Xt;function a(c){let h=0,u=0,d=0;for(let S=0;S<9;S++)n.probe[S].set(0,0,0);let f=0,m=0,x=0,g=0,p=0,y=0,_=0,v=0,R=0,E=0,A=0;c.sort(SM);for(let S=0,M=c.length;S<M;S++){let D=c[S],V=D.color,F=D.intensity,K=D.distance,$=D.shadow&&D.shadow.map?D.shadow.map.texture:null;if(D.isAmbientLight)h+=V.r*F,u+=V.g*F,d+=V.b*F;else if(D.isLightProbe){for(let U=0;U<9;U++)n.probe[U].addScaledVector(D.sh.coefficients[U],F);A++}else if(D.isDirectionalLight){let U=t.get(D);if(U.color.copy(D.color).multiplyScalar(D.intensity),D.castShadow){let B=D.shadow,L=e.get(D);L.shadowIntensity=B.intensity,L.shadowBias=B.bias,L.shadowNormalBias=B.normalBias,L.shadowRadius=B.radius,L.shadowMapSize=B.mapSize,n.directionalShadow[f]=L,n.directionalShadowMap[f]=$,n.directionalShadowMatrix[f]=D.shadow.matrix,y++}n.directional[f]=U,f++}else if(D.isSpotLight){let U=t.get(D);U.position.setFromMatrixPosition(D.matrixWorld),U.color.copy(V).multiplyScalar(F),U.distance=K,U.coneCos=Math.cos(D.angle),U.penumbraCos=Math.cos(D.angle*(1-D.penumbra)),U.decay=D.decay,n.spot[x]=U;let B=D.shadow;if(D.map&&(n.spotLightMap[R]=D.map,R++,B.updateMatrices(D),D.castShadow&&E++),n.spotLightMatrix[x]=B.matrix,D.castShadow){let L=e.get(D);L.shadowIntensity=B.intensity,L.shadowBias=B.bias,L.shadowNormalBias=B.normalBias,L.shadowRadius=B.radius,L.shadowMapSize=B.mapSize,n.spotShadow[x]=L,n.spotShadowMap[x]=$,v++}x++}else if(D.isRectAreaLight){let U=t.get(D);U.color.copy(V).multiplyScalar(F),U.halfWidth.set(D.width*.5,0,0),U.halfHeight.set(0,D.height*.5,0),n.rectArea[g]=U,g++}else if(D.isPointLight){let U=t.get(D);if(U.color.copy(D.color).multiplyScalar(D.intensity),U.distance=D.distance,U.decay=D.decay,D.castShadow){let B=D.shadow,L=e.get(D);L.shadowIntensity=B.intensity,L.shadowBias=B.bias,L.shadowNormalBias=B.normalBias,L.shadowRadius=B.radius,L.shadowMapSize=B.mapSize,L.shadowCameraNear=B.camera.near,L.shadowCameraFar=B.camera.far,n.pointShadow[m]=L,n.pointShadowMap[m]=$,n.pointShadowMatrix[m]=D.shadow.matrix,_++}n.point[m]=U,m++}else if(D.isHemisphereLight){let U=t.get(D);U.skyColor.copy(D.color).multiplyScalar(F),U.groundColor.copy(D.groundColor).multiplyScalar(F),n.hemi[p]=U,p++}}g>0&&(s.has("OES_texture_float_linear")===!0?(n.rectAreaLTC1=Ut.LTC_FLOAT_1,n.rectAreaLTC2=Ut.LTC_FLOAT_2):(n.rectAreaLTC1=Ut.LTC_HALF_1,n.rectAreaLTC2=Ut.LTC_HALF_2)),n.ambient[0]=h,n.ambient[1]=u,n.ambient[2]=d;let C=n.hash;(C.directionalLength!==f||C.pointLength!==m||C.spotLength!==x||C.rectAreaLength!==g||C.hemiLength!==p||C.numDirectionalShadows!==y||C.numPointShadows!==_||C.numSpotShadows!==v||C.numSpotMaps!==R||C.numLightProbes!==A)&&(n.directional.length=f,n.spot.length=x,n.rectArea.length=g,n.point.length=m,n.hemi.length=p,n.directionalShadow.length=y,n.directionalShadowMap.length=y,n.pointShadow.length=_,n.pointShadowMap.length=_,n.spotShadow.length=v,n.spotShadowMap.length=v,n.directionalShadowMatrix.length=y,n.pointShadowMatrix.length=_,n.spotLightMatrix.length=v+R-E,n.spotLightMap.length=R,n.numSpotLightShadowsWithMaps=E,n.numLightProbes=A,C.directionalLength=f,C.pointLength=m,C.spotLength=x,C.rectAreaLength=g,C.hemiLength=p,C.numDirectionalShadows=y,C.numPointShadows=_,C.numSpotShadows=v,C.numSpotMaps=R,C.numLightProbes=A,n.version=bM++)}function l(c,h){let u=0,d=0,f=0,m=0,x=0,g=h.matrixWorldInverse;for(let p=0,y=c.length;p<y;p++){let _=c[p];if(_.isDirectionalLight){let v=n.directional[u];v.direction.setFromMatrixPosition(_.matrixWorld),i.setFromMatrixPosition(_.target.matrixWorld),v.direction.sub(i),v.direction.transformDirection(g),u++}else if(_.isSpotLight){let v=n.spot[f];v.position.setFromMatrixPosition(_.matrixWorld),v.position.applyMatrix4(g),v.direction.setFromMatrixPosition(_.matrixWorld),i.setFromMatrixPosition(_.target.matrixWorld),v.direction.sub(i),v.direction.transformDirection(g),f++}else if(_.isRectAreaLight){let v=n.rectArea[m];v.position.setFromMatrixPosition(_.matrixWorld),v.position.applyMatrix4(g),o.identity(),r.copy(_.matrixWorld),r.premultiply(g),o.extractRotation(r),v.halfWidth.set(_.width*.5,0,0),v.halfHeight.set(0,_.height*.5,0),v.halfWidth.applyMatrix4(o),v.halfHeight.applyMatrix4(o),m++}else if(_.isPointLight){let v=n.point[d];v.position.setFromMatrixPosition(_.matrixWorld),v.position.applyMatrix4(g),d++}else if(_.isHemisphereLight){let v=n.hemi[x];v.direction.setFromMatrixPosition(_.matrixWorld),v.direction.transformDirection(g),x++}}}return{setup:a,setupView:l,state:n}}function Vp(s){let t=new EM(s),e=[],n=[];function i(h){c.camera=h,e.length=0,n.length=0}function r(h){e.push(h)}function o(h){n.push(h)}function a(){t.setup(e)}function l(h){t.setupView(e,h)}let c={lightsArray:e,shadowsArray:n,camera:null,lights:t,transmissionRenderTarget:{}};return{init:i,state:c,setupLights:a,setupLightsView:l,pushLight:r,pushShadow:o}}function TM(s){let t=new WeakMap;function e(i,r=0){let o=t.get(i),a;return o===void 0?(a=new Vp(s),t.set(i,[a])):r>=o.length?(a=new Vp(s),o.push(a)):a=o[r],a}function n(){t=new WeakMap}return{get:e,dispose:n}}var da=class extends ln{static get type(){return"MeshDepthMaterial"}constructor(t){super(),this.isMeshDepthMaterial=!0,this.depthPacking=sm,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.wireframe=!1,this.wireframeLinewidth=1,this.setValues(t)}copy(t){return super.copy(t),this.depthPacking=t.depthPacking,this.map=t.map,this.alphaMap=t.alphaMap,this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this}},fa=class extends ln{static get type(){return"MeshDistanceMaterial"}constructor(t){super(),this.isMeshDistanceMaterial=!0,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.setValues(t)}copy(t){return super.copy(t),this.map=t.map,this.alphaMap=t.alphaMap,this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this}},wM=`void main() {
	gl_Position = vec4( position, 1.0 );
}`,AM=`uniform sampler2D shadow_pass;
uniform vec2 resolution;
uniform float radius;
#include <packing>
void main() {
	const float samples = float( VSM_SAMPLES );
	float mean = 0.0;
	float squared_mean = 0.0;
	float uvStride = samples <= 1.0 ? 0.0 : 2.0 / ( samples - 1.0 );
	float uvStart = samples <= 1.0 ? 0.0 : - 1.0;
	for ( float i = 0.0; i < samples; i ++ ) {
		float uvOffset = uvStart + i * uvStride;
		#ifdef HORIZONTAL_PASS
			vec2 distribution = unpackRGBATo2Half( texture2D( shadow_pass, ( gl_FragCoord.xy + vec2( uvOffset, 0.0 ) * radius ) / resolution ) );
			mean += distribution.x;
			squared_mean += distribution.y * distribution.y + distribution.x * distribution.x;
		#else
			float depth = unpackRGBAToDepth( texture2D( shadow_pass, ( gl_FragCoord.xy + vec2( 0.0, uvOffset ) * radius ) / resolution ) );
			mean += depth;
			squared_mean += depth * depth;
		#endif
	}
	mean = mean / samples;
	squared_mean = squared_mean / samples;
	float std_dev = sqrt( squared_mean - mean * mean );
	gl_FragColor = pack2HalfToRGBA( vec2( mean, std_dev ) );
}`;function RM(s,t,e){let n=new er,i=new nt,r=new nt,o=new me,a=new da({depthPacking:rm}),l=new fa,c={},h=e.maxTextureSize,u={[si]:hn,[hn]:si,[tn]:tn},d=new Te({defines:{VSM_SAMPLES:8},uniforms:{shadow_pass:{value:null},resolution:{value:new nt},radius:{value:4}},vertexShader:wM,fragmentShader:AM}),f=d.clone();f.defines.HORIZONTAL_PASS=1;let m=new $t;m.setAttribute("position",new pe(new Float32Array([-1,-1,.5,3,-1,.5,-1,3,.5]),3));let x=new zt(m,d),g=this;this.enabled=!1,this.autoUpdate=!0,this.needsUpdate=!1,this.type=hf;let p=this.type;this.render=function(E,A,C){if(g.enabled===!1||g.autoUpdate===!1&&g.needsUpdate===!1||E.length===0)return;let S=s.getRenderTarget(),M=s.getActiveCubeFace(),D=s.getActiveMipmapLevel(),V=s.state;V.setBlending(Ke),V.buffers.color.setClear(1,1,1,1),V.buffers.depth.setTest(!0),V.setScissorTest(!1);let F=p!==ui&&this.type===ui,K=p===ui&&this.type!==ui;for(let $=0,U=E.length;$<U;$++){let B=E[$],L=B.shadow;if(L===void 0){console.warn("THREE.WebGLShadowMap:",B,"has no shadow.");continue}if(L.autoUpdate===!1&&L.needsUpdate===!1)continue;i.copy(L.mapSize);let J=L.getFrameExtents();if(i.multiply(J),r.copy(L.mapSize),(i.x>h||i.y>h)&&(i.x>h&&(r.x=Math.floor(h/J.x),i.x=r.x*J.x,L.mapSize.x=r.x),i.y>h&&(r.y=Math.floor(h/J.y),i.y=r.y*J.y,L.mapSize.y=r.y)),L.map===null||F===!0||K===!0){let j=this.type!==ui?{minFilter:je,magFilter:je}:{};L.map!==null&&L.map.dispose(),L.map=new Ue(i.x,i.y,j),L.map.texture.name=B.name+".shadowMap",L.camera.updateProjectionMatrix()}s.setRenderTarget(L.map),s.clear();let st=L.getViewportCount();for(let j=0;j<st;j++){let dt=L.getViewport(j);o.set(r.x*dt.x,r.y*dt.y,r.x*dt.z,r.y*dt.w),V.viewport(o),L.updateMatrices(B,j),n=L.getFrustum(),v(A,C,L.camera,B,this.type)}L.isPointLightShadow!==!0&&this.type===ui&&y(L,C),L.needsUpdate=!1}p=this.type,g.needsUpdate=!1,s.setRenderTarget(S,M,D)};function y(E,A){let C=t.update(x);d.defines.VSM_SAMPLES!==E.blurSamples&&(d.defines.VSM_SAMPLES=E.blurSamples,f.defines.VSM_SAMPLES=E.blurSamples,d.needsUpdate=!0,f.needsUpdate=!0),E.mapPass===null&&(E.mapPass=new Ue(i.x,i.y)),d.uniforms.shadow_pass.value=E.map.texture,d.uniforms.resolution.value=E.mapSize,d.uniforms.radius.value=E.radius,s.setRenderTarget(E.mapPass),s.clear(),s.renderBufferDirect(A,null,C,d,x,null),f.uniforms.shadow_pass.value=E.mapPass.texture,f.uniforms.resolution.value=E.mapSize,f.uniforms.radius.value=E.radius,s.setRenderTarget(E.map),s.clear(),s.renderBufferDirect(A,null,C,f,x,null)}function _(E,A,C,S){let M=null,D=C.isPointLight===!0?E.customDistanceMaterial:E.customDepthMaterial;if(D!==void 0)M=D;else if(M=C.isPointLight===!0?l:a,s.localClippingEnabled&&A.clipShadows===!0&&Array.isArray(A.clippingPlanes)&&A.clippingPlanes.length!==0||A.displacementMap&&A.displacementScale!==0||A.alphaMap&&A.alphaTest>0||A.map&&A.alphaTest>0){let V=M.uuid,F=A.uuid,K=c[V];K===void 0&&(K={},c[V]=K);let $=K[F];$===void 0&&($=M.clone(),K[F]=$,A.addEventListener("dispose",R)),M=$}if(M.visible=A.visible,M.wireframe=A.wireframe,S===ui?M.side=A.shadowSide!==null?A.shadowSide:A.side:M.side=A.shadowSide!==null?A.shadowSide:u[A.side],M.alphaMap=A.alphaMap,M.alphaTest=A.alphaTest,M.map=A.map,M.clipShadows=A.clipShadows,M.clippingPlanes=A.clippingPlanes,M.clipIntersection=A.clipIntersection,M.displacementMap=A.displacementMap,M.displacementScale=A.displacementScale,M.displacementBias=A.displacementBias,M.wireframeLinewidth=A.wireframeLinewidth,M.linewidth=A.linewidth,C.isPointLight===!0&&M.isMeshDistanceMaterial===!0){let V=s.properties.get(M);V.light=C}return M}function v(E,A,C,S,M){if(E.visible===!1)return;if(E.layers.test(A.layers)&&(E.isMesh||E.isLine||E.isPoints)&&(E.castShadow||E.receiveShadow&&M===ui)&&(!E.frustumCulled||n.intersectsObject(E))){E.modelViewMatrix.multiplyMatrices(C.matrixWorldInverse,E.matrixWorld);let F=t.update(E),K=E.material;if(Array.isArray(K)){let $=F.groups;for(let U=0,B=$.length;U<B;U++){let L=$[U],J=K[L.materialIndex];if(J&&J.visible){let st=_(E,J,S,M);E.onBeforeShadow(s,E,A,C,F,st,L),s.renderBufferDirect(C,null,F,st,E,L),E.onAfterShadow(s,E,A,C,F,st,L)}}}else if(K.visible){let $=_(E,K,S,M);E.onBeforeShadow(s,E,A,C,F,$,null),s.renderBufferDirect(C,null,F,$,E,null),E.onAfterShadow(s,E,A,C,F,$,null)}}let V=E.children;for(let F=0,K=V.length;F<K;F++)v(V[F],A,C,S,M)}function R(E){E.target.removeEventListener("dispose",R);for(let C in c){let S=c[C],M=E.target.uuid;M in S&&(S[M].dispose(),delete S[M])}}}var CM={[Wl]:Xl,[Yl]:Jl,[ql]:Kl,[$s]:Zl,[Xl]:Wl,[Jl]:Yl,[Kl]:ql,[Zl]:$s};function PM(s,t){function e(){let H=!1,wt=new me,it=null,gt=new me(0,0,0,0);return{setMask:function(Ft){it!==Ft&&!H&&(s.colorMask(Ft,Ft,Ft,Ft),it=Ft)},setLocked:function(Ft){H=Ft},setClear:function(Ft,Bt,ne,Ie,Re){Re===!0&&(Ft*=Ie,Bt*=Ie,ne*=Ie),wt.set(Ft,Bt,ne,Ie),gt.equals(wt)===!1&&(s.clearColor(Ft,Bt,ne,Ie),gt.copy(wt))},reset:function(){H=!1,it=null,gt.set(-1,0,0,0)}}}function n(){let H=!1,wt=!1,it=null,gt=null,Ft=null;return{setReversed:function(Bt){if(wt!==Bt){let ne=t.get("EXT_clip_control");wt?ne.clipControlEXT(ne.LOWER_LEFT_EXT,ne.ZERO_TO_ONE_EXT):ne.clipControlEXT(ne.LOWER_LEFT_EXT,ne.NEGATIVE_ONE_TO_ONE_EXT);let Ie=Ft;Ft=null,this.setClear(Ie)}wt=Bt},getReversed:function(){return wt},setTest:function(Bt){Bt?ct(s.DEPTH_TEST):yt(s.DEPTH_TEST)},setMask:function(Bt){it!==Bt&&!H&&(s.depthMask(Bt),it=Bt)},setFunc:function(Bt){if(wt&&(Bt=CM[Bt]),gt!==Bt){switch(Bt){case Wl:s.depthFunc(s.NEVER);break;case Xl:s.depthFunc(s.ALWAYS);break;case Yl:s.depthFunc(s.LESS);break;case $s:s.depthFunc(s.LEQUAL);break;case ql:s.depthFunc(s.EQUAL);break;case Zl:s.depthFunc(s.GEQUAL);break;case Jl:s.depthFunc(s.GREATER);break;case Kl:s.depthFunc(s.NOTEQUAL);break;default:s.depthFunc(s.LEQUAL)}gt=Bt}},setLocked:function(Bt){H=Bt},setClear:function(Bt){Ft!==Bt&&(wt&&(Bt=1-Bt),s.clearDepth(Bt),Ft=Bt)},reset:function(){H=!1,it=null,gt=null,Ft=null,wt=!1}}}function i(){let H=!1,wt=null,it=null,gt=null,Ft=null,Bt=null,ne=null,Ie=null,Re=null;return{setTest:function(ve){H||(ve?ct(s.STENCIL_TEST):yt(s.STENCIL_TEST))},setMask:function(ve){wt!==ve&&!H&&(s.stencilMask(ve),wt=ve)},setFunc:function(ve,Ze,ci){(it!==ve||gt!==Ze||Ft!==ci)&&(s.stencilFunc(ve,Ze,ci),it=ve,gt=Ze,Ft=ci)},setOp:function(ve,Ze,ci){(Bt!==ve||ne!==Ze||Ie!==ci)&&(s.stencilOp(ve,Ze,ci),Bt=ve,ne=Ze,Ie=ci)},setLocked:function(ve){H=ve},setClear:function(ve){Re!==ve&&(s.clearStencil(ve),Re=ve)},reset:function(){H=!1,wt=null,it=null,gt=null,Ft=null,Bt=null,ne=null,Ie=null,Re=null}}}let r=new e,o=new n,a=new i,l=new WeakMap,c=new WeakMap,h={},u={},d=new WeakMap,f=[],m=null,x=!1,g=null,p=null,y=null,_=null,v=null,R=null,E=null,A=new Mt(0,0,0),C=0,S=!1,M=null,D=null,V=null,F=null,K=null,$=s.getParameter(s.MAX_COMBINED_TEXTURE_IMAGE_UNITS),U=!1,B=0,L=s.getParameter(s.VERSION);L.indexOf("WebGL")!==-1?(B=parseFloat(/^WebGL (\d)/.exec(L)[1]),U=B>=1):L.indexOf("OpenGL ES")!==-1&&(B=parseFloat(/^OpenGL ES (\d)/.exec(L)[1]),U=B>=2);let J=null,st={},j=s.getParameter(s.SCISSOR_BOX),dt=s.getParameter(s.VIEWPORT),_t=new me().fromArray(j),q=new me().fromArray(dt);function at(H,wt,it,gt){let Ft=new Uint8Array(4),Bt=s.createTexture();s.bindTexture(H,Bt),s.texParameteri(H,s.TEXTURE_MIN_FILTER,s.NEAREST),s.texParameteri(H,s.TEXTURE_MAG_FILTER,s.NEAREST);for(let ne=0;ne<it;ne++)H===s.TEXTURE_3D||H===s.TEXTURE_2D_ARRAY?s.texImage3D(wt,0,s.RGBA,1,1,gt,0,s.RGBA,s.UNSIGNED_BYTE,Ft):s.texImage2D(wt+ne,0,s.RGBA,1,1,0,s.RGBA,s.UNSIGNED_BYTE,Ft);return Bt}let mt={};mt[s.TEXTURE_2D]=at(s.TEXTURE_2D,s.TEXTURE_2D,1),mt[s.TEXTURE_CUBE_MAP]=at(s.TEXTURE_CUBE_MAP,s.TEXTURE_CUBE_MAP_POSITIVE_X,6),mt[s.TEXTURE_2D_ARRAY]=at(s.TEXTURE_2D_ARRAY,s.TEXTURE_2D_ARRAY,1,1),mt[s.TEXTURE_3D]=at(s.TEXTURE_3D,s.TEXTURE_3D,1,1),r.setClear(0,0,0,1),o.setClear(1),a.setClear(0),ct(s.DEPTH_TEST),o.setFunc($s),tt(!1),ut(Hu),ct(s.CULL_FACE),P(Ke);function ct(H){h[H]!==!0&&(s.enable(H),h[H]=!0)}function yt(H){h[H]!==!1&&(s.disable(H),h[H]=!1)}function Q(H,wt){return u[H]!==wt?(s.bindFramebuffer(H,wt),u[H]=wt,H===s.DRAW_FRAMEBUFFER&&(u[s.FRAMEBUFFER]=wt),H===s.FRAMEBUFFER&&(u[s.DRAW_FRAMEBUFFER]=wt),!0):!1}function St(H,wt){let it=f,gt=!1;if(H){it=d.get(wt),it===void 0&&(it=[],d.set(wt,it));let Ft=H.textures;if(it.length!==Ft.length||it[0]!==s.COLOR_ATTACHMENT0){for(let Bt=0,ne=Ft.length;Bt<ne;Bt++)it[Bt]=s.COLOR_ATTACHMENT0+Bt;it.length=Ft.length,gt=!0}}else it[0]!==s.BACK&&(it[0]=s.BACK,gt=!0);gt&&s.drawBuffers(it)}function ft(H){return m!==H?(s.useProgram(H),m=H,!0):!1}let G={[xn]:s.FUNC_ADD,[N0]:s.FUNC_SUBTRACT,[O0]:s.FUNC_REVERSE_SUBTRACT};G[F0]=s.MIN,G[B0]=s.MAX;let Y={[ji]:s.ZERO,[Ua]:s.ONE,[z0]:s.SRC_COLOR,[Yr]:s.SRC_ALPHA,[G0]:s.SRC_ALPHA_SATURATE,[Oa]:s.DST_COLOR,[Na]:s.DST_ALPHA,[k0]:s.ONE_MINUS_SRC_COLOR,[Gl]:s.ONE_MINUS_SRC_ALPHA,[V0]:s.ONE_MINUS_DST_COLOR,[H0]:s.ONE_MINUS_DST_ALPHA,[W0]:s.CONSTANT_COLOR,[X0]:s.ONE_MINUS_CONSTANT_COLOR,[Y0]:s.CONSTANT_ALPHA,[q0]:s.ONE_MINUS_CONSTANT_ALPHA};function P(H,wt,it,gt,Ft,Bt,ne,Ie,Re,ve){if(H===Ke){x===!0&&(yt(s.BLEND),x=!1);return}if(x===!1&&(ct(s.BLEND),x=!0),H!==ao){if(H!==g||ve!==S){if((p!==xn||v!==xn)&&(s.blendEquation(s.FUNC_ADD),p=xn,v=xn),ve)switch(H){case Ks:s.blendFuncSeparate(s.ONE,s.ONE_MINUS_SRC_ALPHA,s.ONE,s.ONE_MINUS_SRC_ALPHA);break;case ta:s.blendFunc(s.ONE,s.ONE);break;case Vu:s.blendFuncSeparate(s.ZERO,s.ONE_MINUS_SRC_COLOR,s.ZERO,s.ONE);break;case Gu:s.blendFuncSeparate(s.ZERO,s.SRC_COLOR,s.ZERO,s.SRC_ALPHA);break;default:console.error("THREE.WebGLState: Invalid blending: ",H);break}else switch(H){case Ks:s.blendFuncSeparate(s.SRC_ALPHA,s.ONE_MINUS_SRC_ALPHA,s.ONE,s.ONE_MINUS_SRC_ALPHA);break;case ta:s.blendFunc(s.SRC_ALPHA,s.ONE);break;case Vu:s.blendFuncSeparate(s.ZERO,s.ONE_MINUS_SRC_COLOR,s.ZERO,s.ONE);break;case Gu:s.blendFunc(s.ZERO,s.SRC_COLOR);break;default:console.error("THREE.WebGLState: Invalid blending: ",H);break}y=null,_=null,R=null,E=null,A.set(0,0,0),C=0,g=H,S=ve}return}Ft=Ft||wt,Bt=Bt||it,ne=ne||gt,(wt!==p||Ft!==v)&&(s.blendEquationSeparate(G[wt],G[Ft]),p=wt,v=Ft),(it!==y||gt!==_||Bt!==R||ne!==E)&&(s.blendFuncSeparate(Y[it],Y[gt],Y[Bt],Y[ne]),y=it,_=gt,R=Bt,E=ne),(Ie.equals(A)===!1||Re!==C)&&(s.blendColor(Ie.r,Ie.g,Ie.b,Re),A.copy(Ie),C=Re),g=H,S=!1}function ht(H,wt){H.side===tn?yt(s.CULL_FACE):ct(s.CULL_FACE);let it=H.side===hn;wt&&(it=!it),tt(it),H.blending===Ks&&H.transparent===!1?P(Ke):P(H.blending,H.blendEquation,H.blendSrc,H.blendDst,H.blendEquationAlpha,H.blendSrcAlpha,H.blendDstAlpha,H.blendColor,H.blendAlpha,H.premultipliedAlpha),o.setFunc(H.depthFunc),o.setTest(H.depthTest),o.setMask(H.depthWrite),r.setMask(H.colorWrite);let gt=H.stencilWrite;a.setTest(gt),gt&&(a.setMask(H.stencilWriteMask),a.setFunc(H.stencilFunc,H.stencilRef,H.stencilFuncMask),a.setOp(H.stencilFail,H.stencilZFail,H.stencilZPass)),It(H.polygonOffset,H.polygonOffsetFactor,H.polygonOffsetUnits),H.alphaToCoverage===!0?ct(s.SAMPLE_ALPHA_TO_COVERAGE):yt(s.SAMPLE_ALPHA_TO_COVERAGE)}function tt(H){M!==H&&(H?s.frontFace(s.CW):s.frontFace(s.CCW),M=H)}function ut(H){H!==L0?(ct(s.CULL_FACE),H!==D&&(H===Hu?s.cullFace(s.BACK):H===U0?s.cullFace(s.FRONT):s.cullFace(s.FRONT_AND_BACK))):yt(s.CULL_FACE),D=H}function rt(H){H!==V&&(U&&s.lineWidth(H),V=H)}function It(H,wt,it){H?(ct(s.POLYGON_OFFSET_FILL),(F!==wt||K!==it)&&(s.polygonOffset(wt,it),F=wt,K=it)):yt(s.POLYGON_OFFSET_FILL)}function Et(H){H?ct(s.SCISSOR_TEST):yt(s.SCISSOR_TEST)}function I(H){H===void 0&&(H=s.TEXTURE0+$-1),J!==H&&(s.activeTexture(H),J=H)}function T(H,wt,it){it===void 0&&(J===null?it=s.TEXTURE0+$-1:it=J);let gt=st[it];gt===void 0&&(gt={type:void 0,texture:void 0},st[it]=gt),(gt.type!==H||gt.texture!==wt)&&(J!==it&&(s.activeTexture(it),J=it),s.bindTexture(H,wt||mt[H]),gt.type=H,gt.texture=wt)}function Z(){let H=st[J];H!==void 0&&H.type!==void 0&&(s.bindTexture(H.type,null),H.type=void 0,H.texture=void 0)}function et(){try{s.compressedTexImage2D.apply(s,arguments)}catch(H){console.error("THREE.WebGLState:",H)}}function pt(){try{s.compressedTexImage3D.apply(s,arguments)}catch(H){console.error("THREE.WebGLState:",H)}}function lt(){try{s.texSubImage2D.apply(s,arguments)}catch(H){console.error("THREE.WebGLState:",H)}}function Nt(){try{s.texSubImage3D.apply(s,arguments)}catch(H){console.error("THREE.WebGLState:",H)}}function Rt(){try{s.compressedTexSubImage2D.apply(s,arguments)}catch(H){console.error("THREE.WebGLState:",H)}}function Lt(){try{s.compressedTexSubImage3D.apply(s,arguments)}catch(H){console.error("THREE.WebGLState:",H)}}function Kt(){try{s.texStorage2D.apply(s,arguments)}catch(H){console.error("THREE.WebGLState:",H)}}function vt(){try{s.texStorage3D.apply(s,arguments)}catch(H){console.error("THREE.WebGLState:",H)}}function Ot(){try{s.texImage2D.apply(s,arguments)}catch(H){console.error("THREE.WebGLState:",H)}}function Jt(){try{s.texImage3D.apply(s,arguments)}catch(H){console.error("THREE.WebGLState:",H)}}function jt(H){_t.equals(H)===!1&&(s.scissor(H.x,H.y,H.z,H.w),_t.copy(H))}function Vt(H){q.equals(H)===!1&&(s.viewport(H.x,H.y,H.z,H.w),q.copy(H))}function he(H,wt){let it=c.get(wt);it===void 0&&(it=new WeakMap,c.set(wt,it));let gt=it.get(H);gt===void 0&&(gt=s.getUniformBlockIndex(wt,H.name),it.set(H,gt))}function Qt(H,wt){let gt=c.get(wt).get(H);l.get(wt)!==gt&&(s.uniformBlockBinding(wt,gt,H.__bindingPointIndex),l.set(wt,gt))}function ue(){s.disable(s.BLEND),s.disable(s.CULL_FACE),s.disable(s.DEPTH_TEST),s.disable(s.POLYGON_OFFSET_FILL),s.disable(s.SCISSOR_TEST),s.disable(s.STENCIL_TEST),s.disable(s.SAMPLE_ALPHA_TO_COVERAGE),s.blendEquation(s.FUNC_ADD),s.blendFunc(s.ONE,s.ZERO),s.blendFuncSeparate(s.ONE,s.ZERO,s.ONE,s.ZERO),s.blendColor(0,0,0,0),s.colorMask(!0,!0,!0,!0),s.clearColor(0,0,0,0),s.depthMask(!0),s.depthFunc(s.LESS),o.setReversed(!1),s.clearDepth(1),s.stencilMask(4294967295),s.stencilFunc(s.ALWAYS,0,4294967295),s.stencilOp(s.KEEP,s.KEEP,s.KEEP),s.clearStencil(0),s.cullFace(s.BACK),s.frontFace(s.CCW),s.polygonOffset(0,0),s.activeTexture(s.TEXTURE0),s.bindFramebuffer(s.FRAMEBUFFER,null),s.bindFramebuffer(s.DRAW_FRAMEBUFFER,null),s.bindFramebuffer(s.READ_FRAMEBUFFER,null),s.useProgram(null),s.lineWidth(1),s.scissor(0,0,s.canvas.width,s.canvas.height),s.viewport(0,0,s.canvas.width,s.canvas.height),h={},J=null,st={},u={},d=new WeakMap,f=[],m=null,x=!1,g=null,p=null,y=null,_=null,v=null,R=null,E=null,A=new Mt(0,0,0),C=0,S=!1,M=null,D=null,V=null,F=null,K=null,_t.set(0,0,s.canvas.width,s.canvas.height),q.set(0,0,s.canvas.width,s.canvas.height),r.reset(),o.reset(),a.reset()}return{buffers:{color:r,depth:o,stencil:a},enable:ct,disable:yt,bindFramebuffer:Q,drawBuffers:St,useProgram:ft,setBlending:P,setMaterial:ht,setFlipSided:tt,setCullFace:ut,setLineWidth:rt,setPolygonOffset:It,setScissorTest:Et,activeTexture:I,bindTexture:T,unbindTexture:Z,compressedTexImage2D:et,compressedTexImage3D:pt,texImage2D:Ot,texImage3D:Jt,updateUBOMapping:he,uniformBlockBinding:Qt,texStorage2D:Kt,texStorage3D:vt,texSubImage2D:lt,texSubImage3D:Nt,compressedTexSubImage2D:Rt,compressedTexSubImage3D:Lt,scissor:jt,viewport:Vt,reset:ue}}function IM(s,t){let e=s.image&&s.image.width?s.image.width/s.image.height:1;return e>t?(s.repeat.x=1,s.repeat.y=e/t,s.offset.x=0,s.offset.y=(1-s.repeat.y)/2):(s.repeat.x=t/e,s.repeat.y=1,s.offset.x=(1-s.repeat.x)/2,s.offset.y=0),s}function DM(s,t){let e=s.image&&s.image.width?s.image.width/s.image.height:1;return e>t?(s.repeat.x=t/e,s.repeat.y=1,s.offset.x=(1-s.repeat.x)/2,s.offset.y=0):(s.repeat.x=1,s.repeat.y=e/t,s.offset.x=0,s.offset.y=(1-s.repeat.y)/2),s}function LM(s){return s.repeat.x=1,s.repeat.y=1,s.offset.x=0,s.offset.y=0,s}function ad(s,t,e,n){let i=UM(n);switch(e){case mf:return s*t;case xf:return s*t;case vf:return s*t*2;case Rh:return s*t/i.components*i.byteLength;case Ba:return s*t/i.components*i.byteLength;case _f:return s*t*2/i.components*i.byteLength;case Ch:return s*t*2/i.components*i.byteLength;case gf:return s*t*3/i.components*i.byteLength;case cn:return s*t*4/i.components*i.byteLength;case Ph:return s*t*4/i.components*i.byteLength;case Xo:case Yo:return Math.floor((s+3)/4)*Math.floor((t+3)/4)*8;case qo:case Zo:return Math.floor((s+3)/4)*Math.floor((t+3)/4)*16;case Ql:case tc:return Math.max(s,16)*Math.max(t,8)/4;case jl:case $l:return Math.max(s,8)*Math.max(t,8)/2;case ec:case nc:return Math.floor((s+3)/4)*Math.floor((t+3)/4)*8;case ic:return Math.floor((s+3)/4)*Math.floor((t+3)/4)*16;case sc:return Math.floor((s+3)/4)*Math.floor((t+3)/4)*16;case rc:return Math.floor((s+4)/5)*Math.floor((t+3)/4)*16;case oc:return Math.floor((s+4)/5)*Math.floor((t+4)/5)*16;case ac:return Math.floor((s+5)/6)*Math.floor((t+4)/5)*16;case lc:return Math.floor((s+5)/6)*Math.floor((t+5)/6)*16;case cc:return Math.floor((s+7)/8)*Math.floor((t+4)/5)*16;case hc:return Math.floor((s+7)/8)*Math.floor((t+5)/6)*16;case uc:return Math.floor((s+7)/8)*Math.floor((t+7)/8)*16;case dc:return Math.floor((s+9)/10)*Math.floor((t+4)/5)*16;case fc:return Math.floor((s+9)/10)*Math.floor((t+5)/6)*16;case pc:return Math.floor((s+9)/10)*Math.floor((t+7)/8)*16;case mc:return Math.floor((s+9)/10)*Math.floor((t+9)/10)*16;case gc:return Math.floor((s+11)/12)*Math.floor((t+9)/10)*16;case xc:return Math.floor((s+11)/12)*Math.floor((t+11)/12)*16;case Jo:case vc:case _c:return Math.ceil(s/4)*Math.ceil(t/4)*16;case yf:case yc:return Math.ceil(s/4)*Math.ceil(t/4)*8;case Mc:case bc:return Math.ceil(s/4)*Math.ceil(t/4)*16}throw new Error(`Unable to determine texture byte length for ${e} format.`)}function UM(s){switch(s){case Zn:case df:return{byteLength:1,components:1};case qr:case ff:case fn:return{byteLength:2,components:1};case wh:case Ah:return{byteLength:2,components:4};case Gi:case Th:case In:return{byteLength:4,components:1};case pf:return{byteLength:4,components:3}}throw new Error(`Unknown texture type ${s}.`)}var NM={contain:IM,cover:DM,fill:LM,getByteLength:ad};function OM(s,t,e,n,i,r,o){let a=t.has("WEBGL_multisampled_render_to_texture")?t.get("WEBGL_multisampled_render_to_texture"):null,l=typeof navigator>"u"?!1:/OculusBrowser/g.test(navigator.userAgent),c=new nt,h=new WeakMap,u,d=new WeakMap,f=!1;try{f=typeof OffscreenCanvas<"u"&&new OffscreenCanvas(1,1).getContext("2d")!==null}catch{}function m(I,T){return f?new OffscreenCanvas(I,T):la("canvas")}function x(I,T,Z){let et=1,pt=Et(I);if((pt.width>Z||pt.height>Z)&&(et=Z/Math.max(pt.width,pt.height)),et<1)if(typeof HTMLImageElement<"u"&&I instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&I instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&I instanceof ImageBitmap||typeof VideoFrame<"u"&&I instanceof VideoFrame){let lt=Math.floor(et*pt.width),Nt=Math.floor(et*pt.height);u===void 0&&(u=m(lt,Nt));let Rt=T?m(lt,Nt):u;return Rt.width=lt,Rt.height=Nt,Rt.getContext("2d").drawImage(I,0,0,lt,Nt),console.warn("THREE.WebGLRenderer: Texture has been resized from ("+pt.width+"x"+pt.height+") to ("+lt+"x"+Nt+")."),Rt}else return"data"in I&&console.warn("THREE.WebGLRenderer: Image in DataTexture is too big ("+pt.width+"x"+pt.height+")."),I;return I}function g(I){return I.generateMipmaps}function p(I){s.generateMipmap(I)}function y(I){return I.isWebGLCubeRenderTarget?s.TEXTURE_CUBE_MAP:I.isWebGL3DRenderTarget?s.TEXTURE_3D:I.isWebGLArrayRenderTarget||I.isCompressedArrayTexture?s.TEXTURE_2D_ARRAY:s.TEXTURE_2D}function _(I,T,Z,et,pt=!1){if(I!==null){if(s[I]!==void 0)return s[I];console.warn("THREE.WebGLRenderer: Attempt to use non-existing WebGL internal format '"+I+"'")}let lt=T;if(T===s.RED&&(Z===s.FLOAT&&(lt=s.R32F),Z===s.HALF_FLOAT&&(lt=s.R16F),Z===s.UNSIGNED_BYTE&&(lt=s.R8)),T===s.RED_INTEGER&&(Z===s.UNSIGNED_BYTE&&(lt=s.R8UI),Z===s.UNSIGNED_SHORT&&(lt=s.R16UI),Z===s.UNSIGNED_INT&&(lt=s.R32UI),Z===s.BYTE&&(lt=s.R8I),Z===s.SHORT&&(lt=s.R16I),Z===s.INT&&(lt=s.R32I)),T===s.RG&&(Z===s.FLOAT&&(lt=s.RG32F),Z===s.HALF_FLOAT&&(lt=s.RG16F),Z===s.UNSIGNED_BYTE&&(lt=s.RG8)),T===s.RG_INTEGER&&(Z===s.UNSIGNED_BYTE&&(lt=s.RG8UI),Z===s.UNSIGNED_SHORT&&(lt=s.RG16UI),Z===s.UNSIGNED_INT&&(lt=s.RG32UI),Z===s.BYTE&&(lt=s.RG8I),Z===s.SHORT&&(lt=s.RG16I),Z===s.INT&&(lt=s.RG32I)),T===s.RGB_INTEGER&&(Z===s.UNSIGNED_BYTE&&(lt=s.RGB8UI),Z===s.UNSIGNED_SHORT&&(lt=s.RGB16UI),Z===s.UNSIGNED_INT&&(lt=s.RGB32UI),Z===s.BYTE&&(lt=s.RGB8I),Z===s.SHORT&&(lt=s.RGB16I),Z===s.INT&&(lt=s.RGB32I)),T===s.RGBA_INTEGER&&(Z===s.UNSIGNED_BYTE&&(lt=s.RGBA8UI),Z===s.UNSIGNED_SHORT&&(lt=s.RGBA16UI),Z===s.UNSIGNED_INT&&(lt=s.RGBA32UI),Z===s.BYTE&&(lt=s.RGBA8I),Z===s.SHORT&&(lt=s.RGBA16I),Z===s.INT&&(lt=s.RGBA32I)),T===s.RGB&&Z===s.UNSIGNED_INT_5_9_9_9_REV&&(lt=s.RGB9_E5),T===s.RGBA){let Nt=pt?za:fe.getTransfer(et);Z===s.FLOAT&&(lt=s.RGBA32F),Z===s.HALF_FLOAT&&(lt=s.RGBA16F),Z===s.UNSIGNED_BYTE&&(lt=Nt===_e?s.SRGB8_ALPHA8:s.RGBA8),Z===s.UNSIGNED_SHORT_4_4_4_4&&(lt=s.RGBA4),Z===s.UNSIGNED_SHORT_5_5_5_1&&(lt=s.RGB5_A1)}return(lt===s.R16F||lt===s.R32F||lt===s.RG16F||lt===s.RG32F||lt===s.RGBA16F||lt===s.RGBA32F)&&t.get("EXT_color_buffer_float"),lt}function v(I,T){let Z;return I?T===null||T===Gi||T===Wi?Z=s.DEPTH24_STENCIL8:T===In?Z=s.DEPTH32F_STENCIL8:T===qr&&(Z=s.DEPTH24_STENCIL8,console.warn("DepthTexture: 16 bit depth attachment is not supported with stencil. Using 24-bit attachment.")):T===null||T===Gi||T===Wi?Z=s.DEPTH_COMPONENT24:T===In?Z=s.DEPTH_COMPONENT32F:T===qr&&(Z=s.DEPTH_COMPONENT16),Z}function R(I,T){return g(I)===!0||I.isFramebufferTexture&&I.minFilter!==je&&I.minFilter!==Ve?Math.log2(Math.max(T.width,T.height))+1:I.mipmaps!==void 0&&I.mipmaps.length>0?I.mipmaps.length:I.isCompressedTexture&&Array.isArray(I.image)?T.mipmaps.length:1}function E(I){let T=I.target;T.removeEventListener("dispose",E),C(T),T.isVideoTexture&&h.delete(T)}function A(I){let T=I.target;T.removeEventListener("dispose",A),M(T)}function C(I){let T=n.get(I);if(T.__webglInit===void 0)return;let Z=I.source,et=d.get(Z);if(et){let pt=et[T.__cacheKey];pt.usedTimes--,pt.usedTimes===0&&S(I),Object.keys(et).length===0&&d.delete(Z)}n.remove(I)}function S(I){let T=n.get(I);s.deleteTexture(T.__webglTexture);let Z=I.source,et=d.get(Z);delete et[T.__cacheKey],o.memory.textures--}function M(I){let T=n.get(I);if(I.depthTexture&&(I.depthTexture.dispose(),n.remove(I.depthTexture)),I.isWebGLCubeRenderTarget)for(let et=0;et<6;et++){if(Array.isArray(T.__webglFramebuffer[et]))for(let pt=0;pt<T.__webglFramebuffer[et].length;pt++)s.deleteFramebuffer(T.__webglFramebuffer[et][pt]);else s.deleteFramebuffer(T.__webglFramebuffer[et]);T.__webglDepthbuffer&&s.deleteRenderbuffer(T.__webglDepthbuffer[et])}else{if(Array.isArray(T.__webglFramebuffer))for(let et=0;et<T.__webglFramebuffer.length;et++)s.deleteFramebuffer(T.__webglFramebuffer[et]);else s.deleteFramebuffer(T.__webglFramebuffer);if(T.__webglDepthbuffer&&s.deleteRenderbuffer(T.__webglDepthbuffer),T.__webglMultisampledFramebuffer&&s.deleteFramebuffer(T.__webglMultisampledFramebuffer),T.__webglColorRenderbuffer)for(let et=0;et<T.__webglColorRenderbuffer.length;et++)T.__webglColorRenderbuffer[et]&&s.deleteRenderbuffer(T.__webglColorRenderbuffer[et]);T.__webglDepthRenderbuffer&&s.deleteRenderbuffer(T.__webglDepthRenderbuffer)}let Z=I.textures;for(let et=0,pt=Z.length;et<pt;et++){let lt=n.get(Z[et]);lt.__webglTexture&&(s.deleteTexture(lt.__webglTexture),o.memory.textures--),n.remove(Z[et])}n.remove(I)}let D=0;function V(){D=0}function F(){let I=D;return I>=i.maxTextures&&console.warn("THREE.WebGLTextures: Trying to use "+I+" texture units while this GPU supports only "+i.maxTextures),D+=1,I}function K(I){let T=[];return T.push(I.wrapS),T.push(I.wrapT),T.push(I.wrapR||0),T.push(I.magFilter),T.push(I.minFilter),T.push(I.anisotropy),T.push(I.internalFormat),T.push(I.format),T.push(I.type),T.push(I.generateMipmaps),T.push(I.premultiplyAlpha),T.push(I.flipY),T.push(I.unpackAlignment),T.push(I.colorSpace),T.join()}function $(I,T){let Z=n.get(I);if(I.isVideoTexture&&rt(I),I.isRenderTargetTexture===!1&&I.version>0&&Z.__version!==I.version){let et=I.image;if(et===null)console.warn("THREE.WebGLRenderer: Texture marked for update but no image data found.");else if(et.complete===!1)console.warn("THREE.WebGLRenderer: Texture marked for update but image is incomplete");else{q(Z,I,T);return}}e.bindTexture(s.TEXTURE_2D,Z.__webglTexture,s.TEXTURE0+T)}function U(I,T){let Z=n.get(I);if(I.version>0&&Z.__version!==I.version){q(Z,I,T);return}e.bindTexture(s.TEXTURE_2D_ARRAY,Z.__webglTexture,s.TEXTURE0+T)}function B(I,T){let Z=n.get(I);if(I.version>0&&Z.__version!==I.version){q(Z,I,T);return}e.bindTexture(s.TEXTURE_3D,Z.__webglTexture,s.TEXTURE0+T)}function L(I,T){let Z=n.get(I);if(I.version>0&&Z.__version!==I.version){at(Z,I,T);return}e.bindTexture(s.TEXTURE_CUBE_MAP,Z.__webglTexture,s.TEXTURE0+T)}let J={[Sn]:s.REPEAT,[qn]:s.CLAMP_TO_EDGE,[ia]:s.MIRRORED_REPEAT},st={[je]:s.NEAREST,[uf]:s.NEAREST_MIPMAP_NEAREST,[kr]:s.NEAREST_MIPMAP_LINEAR,[Ve]:s.LINEAR,[Wo]:s.LINEAR_MIPMAP_NEAREST,[fi]:s.LINEAR_MIPMAP_LINEAR},j={[am]:s.NEVER,[fm]:s.ALWAYS,[lm]:s.LESS,[bf]:s.LEQUAL,[cm]:s.EQUAL,[dm]:s.GEQUAL,[hm]:s.GREATER,[um]:s.NOTEQUAL};function dt(I,T){if(T.type===In&&t.has("OES_texture_float_linear")===!1&&(T.magFilter===Ve||T.magFilter===Wo||T.magFilter===kr||T.magFilter===fi||T.minFilter===Ve||T.minFilter===Wo||T.minFilter===kr||T.minFilter===fi)&&console.warn("THREE.WebGLRenderer: Unable to use linear filtering with floating point textures. OES_texture_float_linear not supported on this device."),s.texParameteri(I,s.TEXTURE_WRAP_S,J[T.wrapS]),s.texParameteri(I,s.TEXTURE_WRAP_T,J[T.wrapT]),(I===s.TEXTURE_3D||I===s.TEXTURE_2D_ARRAY)&&s.texParameteri(I,s.TEXTURE_WRAP_R,J[T.wrapR]),s.texParameteri(I,s.TEXTURE_MAG_FILTER,st[T.magFilter]),s.texParameteri(I,s.TEXTURE_MIN_FILTER,st[T.minFilter]),T.compareFunction&&(s.texParameteri(I,s.TEXTURE_COMPARE_MODE,s.COMPARE_REF_TO_TEXTURE),s.texParameteri(I,s.TEXTURE_COMPARE_FUNC,j[T.compareFunction])),t.has("EXT_texture_filter_anisotropic")===!0){if(T.magFilter===je||T.minFilter!==kr&&T.minFilter!==fi||T.type===In&&t.has("OES_texture_float_linear")===!1)return;if(T.anisotropy>1||n.get(T).__currentAnisotropy){let Z=t.get("EXT_texture_filter_anisotropic");s.texParameterf(I,Z.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(T.anisotropy,i.getMaxAnisotropy())),n.get(T).__currentAnisotropy=T.anisotropy}}}function _t(I,T){let Z=!1;I.__webglInit===void 0&&(I.__webglInit=!0,T.addEventListener("dispose",E));let et=T.source,pt=d.get(et);pt===void 0&&(pt={},d.set(et,pt));let lt=K(T);if(lt!==I.__cacheKey){pt[lt]===void 0&&(pt[lt]={texture:s.createTexture(),usedTimes:0},o.memory.textures++,Z=!0),pt[lt].usedTimes++;let Nt=pt[I.__cacheKey];Nt!==void 0&&(pt[I.__cacheKey].usedTimes--,Nt.usedTimes===0&&S(T)),I.__cacheKey=lt,I.__webglTexture=pt[lt].texture}return Z}function q(I,T,Z){let et=s.TEXTURE_2D;(T.isDataArrayTexture||T.isCompressedArrayTexture)&&(et=s.TEXTURE_2D_ARRAY),T.isData3DTexture&&(et=s.TEXTURE_3D);let pt=_t(I,T),lt=T.source;e.bindTexture(et,I.__webglTexture,s.TEXTURE0+Z);let Nt=n.get(lt);if(lt.version!==Nt.__version||pt===!0){e.activeTexture(s.TEXTURE0+Z);let Rt=fe.getPrimaries(fe.workingColorSpace),Lt=T.colorSpace===Oi?null:fe.getPrimaries(T.colorSpace),Kt=T.colorSpace===Oi||Rt===Lt?s.NONE:s.BROWSER_DEFAULT_WEBGL;s.pixelStorei(s.UNPACK_FLIP_Y_WEBGL,T.flipY),s.pixelStorei(s.UNPACK_PREMULTIPLY_ALPHA_WEBGL,T.premultiplyAlpha),s.pixelStorei(s.UNPACK_ALIGNMENT,T.unpackAlignment),s.pixelStorei(s.UNPACK_COLORSPACE_CONVERSION_WEBGL,Kt);let vt=x(T.image,!1,i.maxTextureSize);vt=It(T,vt);let Ot=r.convert(T.format,T.colorSpace),Jt=r.convert(T.type),jt=_(T.internalFormat,Ot,Jt,T.colorSpace,T.isVideoTexture);dt(et,T);let Vt,he=T.mipmaps,Qt=T.isVideoTexture!==!0,ue=Nt.__version===void 0||pt===!0,H=lt.dataReady,wt=R(T,vt);if(T.isDepthTexture)jt=v(T.format===Xi,T.type),ue&&(Qt?e.texStorage2D(s.TEXTURE_2D,1,jt,vt.width,vt.height):e.texImage2D(s.TEXTURE_2D,0,jt,vt.width,vt.height,0,Ot,Jt,null));else if(T.isDataTexture)if(he.length>0){Qt&&ue&&e.texStorage2D(s.TEXTURE_2D,wt,jt,he[0].width,he[0].height);for(let it=0,gt=he.length;it<gt;it++)Vt=he[it],Qt?H&&e.texSubImage2D(s.TEXTURE_2D,it,0,0,Vt.width,Vt.height,Ot,Jt,Vt.data):e.texImage2D(s.TEXTURE_2D,it,jt,Vt.width,Vt.height,0,Ot,Jt,Vt.data);T.generateMipmaps=!1}else Qt?(ue&&e.texStorage2D(s.TEXTURE_2D,wt,jt,vt.width,vt.height),H&&e.texSubImage2D(s.TEXTURE_2D,0,0,0,vt.width,vt.height,Ot,Jt,vt.data)):e.texImage2D(s.TEXTURE_2D,0,jt,vt.width,vt.height,0,Ot,Jt,vt.data);else if(T.isCompressedTexture)if(T.isCompressedArrayTexture){Qt&&ue&&e.texStorage3D(s.TEXTURE_2D_ARRAY,wt,jt,he[0].width,he[0].height,vt.depth);for(let it=0,gt=he.length;it<gt;it++)if(Vt=he[it],T.format!==cn)if(Ot!==null)if(Qt){if(H)if(T.layerUpdates.size>0){let Ft=ad(Vt.width,Vt.height,T.format,T.type);for(let Bt of T.layerUpdates){let ne=Vt.data.subarray(Bt*Ft/Vt.data.BYTES_PER_ELEMENT,(Bt+1)*Ft/Vt.data.BYTES_PER_ELEMENT);e.compressedTexSubImage3D(s.TEXTURE_2D_ARRAY,it,0,0,Bt,Vt.width,Vt.height,1,Ot,ne)}T.clearLayerUpdates()}else e.compressedTexSubImage3D(s.TEXTURE_2D_ARRAY,it,0,0,0,Vt.width,Vt.height,vt.depth,Ot,Vt.data)}else e.compressedTexImage3D(s.TEXTURE_2D_ARRAY,it,jt,Vt.width,Vt.height,vt.depth,0,Vt.data,0,0);else console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()");else Qt?H&&e.texSubImage3D(s.TEXTURE_2D_ARRAY,it,0,0,0,Vt.width,Vt.height,vt.depth,Ot,Jt,Vt.data):e.texImage3D(s.TEXTURE_2D_ARRAY,it,jt,Vt.width,Vt.height,vt.depth,0,Ot,Jt,Vt.data)}else{Qt&&ue&&e.texStorage2D(s.TEXTURE_2D,wt,jt,he[0].width,he[0].height);for(let it=0,gt=he.length;it<gt;it++)Vt=he[it],T.format!==cn?Ot!==null?Qt?H&&e.compressedTexSubImage2D(s.TEXTURE_2D,it,0,0,Vt.width,Vt.height,Ot,Vt.data):e.compressedTexImage2D(s.TEXTURE_2D,it,jt,Vt.width,Vt.height,0,Vt.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()"):Qt?H&&e.texSubImage2D(s.TEXTURE_2D,it,0,0,Vt.width,Vt.height,Ot,Jt,Vt.data):e.texImage2D(s.TEXTURE_2D,it,jt,Vt.width,Vt.height,0,Ot,Jt,Vt.data)}else if(T.isDataArrayTexture)if(Qt){if(ue&&e.texStorage3D(s.TEXTURE_2D_ARRAY,wt,jt,vt.width,vt.height,vt.depth),H)if(T.layerUpdates.size>0){let it=ad(vt.width,vt.height,T.format,T.type);for(let gt of T.layerUpdates){let Ft=vt.data.subarray(gt*it/vt.data.BYTES_PER_ELEMENT,(gt+1)*it/vt.data.BYTES_PER_ELEMENT);e.texSubImage3D(s.TEXTURE_2D_ARRAY,0,0,0,gt,vt.width,vt.height,1,Ot,Jt,Ft)}T.clearLayerUpdates()}else e.texSubImage3D(s.TEXTURE_2D_ARRAY,0,0,0,0,vt.width,vt.height,vt.depth,Ot,Jt,vt.data)}else e.texImage3D(s.TEXTURE_2D_ARRAY,0,jt,vt.width,vt.height,vt.depth,0,Ot,Jt,vt.data);else if(T.isData3DTexture)Qt?(ue&&e.texStorage3D(s.TEXTURE_3D,wt,jt,vt.width,vt.height,vt.depth),H&&e.texSubImage3D(s.TEXTURE_3D,0,0,0,0,vt.width,vt.height,vt.depth,Ot,Jt,vt.data)):e.texImage3D(s.TEXTURE_3D,0,jt,vt.width,vt.height,vt.depth,0,Ot,Jt,vt.data);else if(T.isFramebufferTexture){if(ue)if(Qt)e.texStorage2D(s.TEXTURE_2D,wt,jt,vt.width,vt.height);else{let it=vt.width,gt=vt.height;for(let Ft=0;Ft<wt;Ft++)e.texImage2D(s.TEXTURE_2D,Ft,jt,it,gt,0,Ot,Jt,null),it>>=1,gt>>=1}}else if(he.length>0){if(Qt&&ue){let it=Et(he[0]);e.texStorage2D(s.TEXTURE_2D,wt,jt,it.width,it.height)}for(let it=0,gt=he.length;it<gt;it++)Vt=he[it],Qt?H&&e.texSubImage2D(s.TEXTURE_2D,it,0,0,Ot,Jt,Vt):e.texImage2D(s.TEXTURE_2D,it,jt,Ot,Jt,Vt);T.generateMipmaps=!1}else if(Qt){if(ue){let it=Et(vt);e.texStorage2D(s.TEXTURE_2D,wt,jt,it.width,it.height)}H&&e.texSubImage2D(s.TEXTURE_2D,0,0,0,Ot,Jt,vt)}else e.texImage2D(s.TEXTURE_2D,0,jt,Ot,Jt,vt);g(T)&&p(et),Nt.__version=lt.version,T.onUpdate&&T.onUpdate(T)}I.__version=T.version}function at(I,T,Z){if(T.image.length!==6)return;let et=_t(I,T),pt=T.source;e.bindTexture(s.TEXTURE_CUBE_MAP,I.__webglTexture,s.TEXTURE0+Z);let lt=n.get(pt);if(pt.version!==lt.__version||et===!0){e.activeTexture(s.TEXTURE0+Z);let Nt=fe.getPrimaries(fe.workingColorSpace),Rt=T.colorSpace===Oi?null:fe.getPrimaries(T.colorSpace),Lt=T.colorSpace===Oi||Nt===Rt?s.NONE:s.BROWSER_DEFAULT_WEBGL;s.pixelStorei(s.UNPACK_FLIP_Y_WEBGL,T.flipY),s.pixelStorei(s.UNPACK_PREMULTIPLY_ALPHA_WEBGL,T.premultiplyAlpha),s.pixelStorei(s.UNPACK_ALIGNMENT,T.unpackAlignment),s.pixelStorei(s.UNPACK_COLORSPACE_CONVERSION_WEBGL,Lt);let Kt=T.isCompressedTexture||T.image[0].isCompressedTexture,vt=T.image[0]&&T.image[0].isDataTexture,Ot=[];for(let gt=0;gt<6;gt++)!Kt&&!vt?Ot[gt]=x(T.image[gt],!0,i.maxCubemapSize):Ot[gt]=vt?T.image[gt].image:T.image[gt],Ot[gt]=It(T,Ot[gt]);let Jt=Ot[0],jt=r.convert(T.format,T.colorSpace),Vt=r.convert(T.type),he=_(T.internalFormat,jt,Vt,T.colorSpace),Qt=T.isVideoTexture!==!0,ue=lt.__version===void 0||et===!0,H=pt.dataReady,wt=R(T,Jt);dt(s.TEXTURE_CUBE_MAP,T);let it;if(Kt){Qt&&ue&&e.texStorage2D(s.TEXTURE_CUBE_MAP,wt,he,Jt.width,Jt.height);for(let gt=0;gt<6;gt++){it=Ot[gt].mipmaps;for(let Ft=0;Ft<it.length;Ft++){let Bt=it[Ft];T.format!==cn?jt!==null?Qt?H&&e.compressedTexSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,Ft,0,0,Bt.width,Bt.height,jt,Bt.data):e.compressedTexImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,Ft,he,Bt.width,Bt.height,0,Bt.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .setTextureCube()"):Qt?H&&e.texSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,Ft,0,0,Bt.width,Bt.height,jt,Vt,Bt.data):e.texImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,Ft,he,Bt.width,Bt.height,0,jt,Vt,Bt.data)}}}else{if(it=T.mipmaps,Qt&&ue){it.length>0&&wt++;let gt=Et(Ot[0]);e.texStorage2D(s.TEXTURE_CUBE_MAP,wt,he,gt.width,gt.height)}for(let gt=0;gt<6;gt++)if(vt){Qt?H&&e.texSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,0,0,0,Ot[gt].width,Ot[gt].height,jt,Vt,Ot[gt].data):e.texImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,0,he,Ot[gt].width,Ot[gt].height,0,jt,Vt,Ot[gt].data);for(let Ft=0;Ft<it.length;Ft++){let ne=it[Ft].image[gt].image;Qt?H&&e.texSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,Ft+1,0,0,ne.width,ne.height,jt,Vt,ne.data):e.texImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,Ft+1,he,ne.width,ne.height,0,jt,Vt,ne.data)}}else{Qt?H&&e.texSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,0,0,0,jt,Vt,Ot[gt]):e.texImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,0,he,jt,Vt,Ot[gt]);for(let Ft=0;Ft<it.length;Ft++){let Bt=it[Ft];Qt?H&&e.texSubImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,Ft+1,0,0,jt,Vt,Bt.image[gt]):e.texImage2D(s.TEXTURE_CUBE_MAP_POSITIVE_X+gt,Ft+1,he,jt,Vt,Bt.image[gt])}}}g(T)&&p(s.TEXTURE_CUBE_MAP),lt.__version=pt.version,T.onUpdate&&T.onUpdate(T)}I.__version=T.version}function mt(I,T,Z,et,pt,lt){let Nt=r.convert(Z.format,Z.colorSpace),Rt=r.convert(Z.type),Lt=_(Z.internalFormat,Nt,Rt,Z.colorSpace),Kt=n.get(T),vt=n.get(Z);if(vt.__renderTarget=T,!Kt.__hasExternalTextures){let Ot=Math.max(1,T.width>>lt),Jt=Math.max(1,T.height>>lt);pt===s.TEXTURE_3D||pt===s.TEXTURE_2D_ARRAY?e.texImage3D(pt,lt,Lt,Ot,Jt,T.depth,0,Nt,Rt,null):e.texImage2D(pt,lt,Lt,Ot,Jt,0,Nt,Rt,null)}e.bindFramebuffer(s.FRAMEBUFFER,I),ut(T)?a.framebufferTexture2DMultisampleEXT(s.FRAMEBUFFER,et,pt,vt.__webglTexture,0,tt(T)):(pt===s.TEXTURE_2D||pt>=s.TEXTURE_CUBE_MAP_POSITIVE_X&&pt<=s.TEXTURE_CUBE_MAP_NEGATIVE_Z)&&s.framebufferTexture2D(s.FRAMEBUFFER,et,pt,vt.__webglTexture,lt),e.bindFramebuffer(s.FRAMEBUFFER,null)}function ct(I,T,Z){if(s.bindRenderbuffer(s.RENDERBUFFER,I),T.depthBuffer){let et=T.depthTexture,pt=et&&et.isDepthTexture?et.type:null,lt=v(T.stencilBuffer,pt),Nt=T.stencilBuffer?s.DEPTH_STENCIL_ATTACHMENT:s.DEPTH_ATTACHMENT,Rt=tt(T);ut(T)?a.renderbufferStorageMultisampleEXT(s.RENDERBUFFER,Rt,lt,T.width,T.height):Z?s.renderbufferStorageMultisample(s.RENDERBUFFER,Rt,lt,T.width,T.height):s.renderbufferStorage(s.RENDERBUFFER,lt,T.width,T.height),s.framebufferRenderbuffer(s.FRAMEBUFFER,Nt,s.RENDERBUFFER,I)}else{let et=T.textures;for(let pt=0;pt<et.length;pt++){let lt=et[pt],Nt=r.convert(lt.format,lt.colorSpace),Rt=r.convert(lt.type),Lt=_(lt.internalFormat,Nt,Rt,lt.colorSpace),Kt=tt(T);Z&&ut(T)===!1?s.renderbufferStorageMultisample(s.RENDERBUFFER,Kt,Lt,T.width,T.height):ut(T)?a.renderbufferStorageMultisampleEXT(s.RENDERBUFFER,Kt,Lt,T.width,T.height):s.renderbufferStorage(s.RENDERBUFFER,Lt,T.width,T.height)}}s.bindRenderbuffer(s.RENDERBUFFER,null)}function yt(I,T){if(T&&T.isWebGLCubeRenderTarget)throw new Error("Depth Texture with cube render targets is not supported");if(e.bindFramebuffer(s.FRAMEBUFFER,I),!(T.depthTexture&&T.depthTexture.isDepthTexture))throw new Error("renderTarget.depthTexture must be an instance of THREE.DepthTexture");let et=n.get(T.depthTexture);et.__renderTarget=T,(!et.__webglTexture||T.depthTexture.image.width!==T.width||T.depthTexture.image.height!==T.height)&&(T.depthTexture.image.width=T.width,T.depthTexture.image.height=T.height,T.depthTexture.needsUpdate=!0),$(T.depthTexture,0);let pt=et.__webglTexture,lt=tt(T);if(T.depthTexture.format===js)ut(T)?a.framebufferTexture2DMultisampleEXT(s.FRAMEBUFFER,s.DEPTH_ATTACHMENT,s.TEXTURE_2D,pt,0,lt):s.framebufferTexture2D(s.FRAMEBUFFER,s.DEPTH_ATTACHMENT,s.TEXTURE_2D,pt,0);else if(T.depthTexture.format===Xi)ut(T)?a.framebufferTexture2DMultisampleEXT(s.FRAMEBUFFER,s.DEPTH_STENCIL_ATTACHMENT,s.TEXTURE_2D,pt,0,lt):s.framebufferTexture2D(s.FRAMEBUFFER,s.DEPTH_STENCIL_ATTACHMENT,s.TEXTURE_2D,pt,0);else throw new Error("Unknown depthTexture format")}function Q(I){let T=n.get(I),Z=I.isWebGLCubeRenderTarget===!0;if(T.__boundDepthTexture!==I.depthTexture){let et=I.depthTexture;if(T.__depthDisposeCallback&&T.__depthDisposeCallback(),et){let pt=()=>{delete T.__boundDepthTexture,delete T.__depthDisposeCallback,et.removeEventListener("dispose",pt)};et.addEventListener("dispose",pt),T.__depthDisposeCallback=pt}T.__boundDepthTexture=et}if(I.depthTexture&&!T.__autoAllocateDepthBuffer){if(Z)throw new Error("target.depthTexture not supported in Cube render targets");yt(T.__webglFramebuffer,I)}else if(Z){T.__webglDepthbuffer=[];for(let et=0;et<6;et++)if(e.bindFramebuffer(s.FRAMEBUFFER,T.__webglFramebuffer[et]),T.__webglDepthbuffer[et]===void 0)T.__webglDepthbuffer[et]=s.createRenderbuffer(),ct(T.__webglDepthbuffer[et],I,!1);else{let pt=I.stencilBuffer?s.DEPTH_STENCIL_ATTACHMENT:s.DEPTH_ATTACHMENT,lt=T.__webglDepthbuffer[et];s.bindRenderbuffer(s.RENDERBUFFER,lt),s.framebufferRenderbuffer(s.FRAMEBUFFER,pt,s.RENDERBUFFER,lt)}}else if(e.bindFramebuffer(s.FRAMEBUFFER,T.__webglFramebuffer),T.__webglDepthbuffer===void 0)T.__webglDepthbuffer=s.createRenderbuffer(),ct(T.__webglDepthbuffer,I,!1);else{let et=I.stencilBuffer?s.DEPTH_STENCIL_ATTACHMENT:s.DEPTH_ATTACHMENT,pt=T.__webglDepthbuffer;s.bindRenderbuffer(s.RENDERBUFFER,pt),s.framebufferRenderbuffer(s.FRAMEBUFFER,et,s.RENDERBUFFER,pt)}e.bindFramebuffer(s.FRAMEBUFFER,null)}function St(I,T,Z){let et=n.get(I);T!==void 0&&mt(et.__webglFramebuffer,I,I.texture,s.COLOR_ATTACHMENT0,s.TEXTURE_2D,0),Z!==void 0&&Q(I)}function ft(I){let T=I.texture,Z=n.get(I),et=n.get(T);I.addEventListener("dispose",A);let pt=I.textures,lt=I.isWebGLCubeRenderTarget===!0,Nt=pt.length>1;if(Nt||(et.__webglTexture===void 0&&(et.__webglTexture=s.createTexture()),et.__version=T.version,o.memory.textures++),lt){Z.__webglFramebuffer=[];for(let Rt=0;Rt<6;Rt++)if(T.mipmaps&&T.mipmaps.length>0){Z.__webglFramebuffer[Rt]=[];for(let Lt=0;Lt<T.mipmaps.length;Lt++)Z.__webglFramebuffer[Rt][Lt]=s.createFramebuffer()}else Z.__webglFramebuffer[Rt]=s.createFramebuffer()}else{if(T.mipmaps&&T.mipmaps.length>0){Z.__webglFramebuffer=[];for(let Rt=0;Rt<T.mipmaps.length;Rt++)Z.__webglFramebuffer[Rt]=s.createFramebuffer()}else Z.__webglFramebuffer=s.createFramebuffer();if(Nt)for(let Rt=0,Lt=pt.length;Rt<Lt;Rt++){let Kt=n.get(pt[Rt]);Kt.__webglTexture===void 0&&(Kt.__webglTexture=s.createTexture(),o.memory.textures++)}if(I.samples>0&&ut(I)===!1){Z.__webglMultisampledFramebuffer=s.createFramebuffer(),Z.__webglColorRenderbuffer=[],e.bindFramebuffer(s.FRAMEBUFFER,Z.__webglMultisampledFramebuffer);for(let Rt=0;Rt<pt.length;Rt++){let Lt=pt[Rt];Z.__webglColorRenderbuffer[Rt]=s.createRenderbuffer(),s.bindRenderbuffer(s.RENDERBUFFER,Z.__webglColorRenderbuffer[Rt]);let Kt=r.convert(Lt.format,Lt.colorSpace),vt=r.convert(Lt.type),Ot=_(Lt.internalFormat,Kt,vt,Lt.colorSpace,I.isXRRenderTarget===!0),Jt=tt(I);s.renderbufferStorageMultisample(s.RENDERBUFFER,Jt,Ot,I.width,I.height),s.framebufferRenderbuffer(s.FRAMEBUFFER,s.COLOR_ATTACHMENT0+Rt,s.RENDERBUFFER,Z.__webglColorRenderbuffer[Rt])}s.bindRenderbuffer(s.RENDERBUFFER,null),I.depthBuffer&&(Z.__webglDepthRenderbuffer=s.createRenderbuffer(),ct(Z.__webglDepthRenderbuffer,I,!0)),e.bindFramebuffer(s.FRAMEBUFFER,null)}}if(lt){e.bindTexture(s.TEXTURE_CUBE_MAP,et.__webglTexture),dt(s.TEXTURE_CUBE_MAP,T);for(let Rt=0;Rt<6;Rt++)if(T.mipmaps&&T.mipmaps.length>0)for(let Lt=0;Lt<T.mipmaps.length;Lt++)mt(Z.__webglFramebuffer[Rt][Lt],I,T,s.COLOR_ATTACHMENT0,s.TEXTURE_CUBE_MAP_POSITIVE_X+Rt,Lt);else mt(Z.__webglFramebuffer[Rt],I,T,s.COLOR_ATTACHMENT0,s.TEXTURE_CUBE_MAP_POSITIVE_X+Rt,0);g(T)&&p(s.TEXTURE_CUBE_MAP),e.unbindTexture()}else if(Nt){for(let Rt=0,Lt=pt.length;Rt<Lt;Rt++){let Kt=pt[Rt],vt=n.get(Kt);e.bindTexture(s.TEXTURE_2D,vt.__webglTexture),dt(s.TEXTURE_2D,Kt),mt(Z.__webglFramebuffer,I,Kt,s.COLOR_ATTACHMENT0+Rt,s.TEXTURE_2D,0),g(Kt)&&p(s.TEXTURE_2D)}e.unbindTexture()}else{let Rt=s.TEXTURE_2D;if((I.isWebGL3DRenderTarget||I.isWebGLArrayRenderTarget)&&(Rt=I.isWebGL3DRenderTarget?s.TEXTURE_3D:s.TEXTURE_2D_ARRAY),e.bindTexture(Rt,et.__webglTexture),dt(Rt,T),T.mipmaps&&T.mipmaps.length>0)for(let Lt=0;Lt<T.mipmaps.length;Lt++)mt(Z.__webglFramebuffer[Lt],I,T,s.COLOR_ATTACHMENT0,Rt,Lt);else mt(Z.__webglFramebuffer,I,T,s.COLOR_ATTACHMENT0,Rt,0);g(T)&&p(Rt),e.unbindTexture()}I.depthBuffer&&Q(I)}function G(I){let T=I.textures;for(let Z=0,et=T.length;Z<et;Z++){let pt=T[Z];if(g(pt)){let lt=y(I),Nt=n.get(pt).__webglTexture;e.bindTexture(lt,Nt),p(lt),e.unbindTexture()}}}let Y=[],P=[];function ht(I){if(I.samples>0){if(ut(I)===!1){let T=I.textures,Z=I.width,et=I.height,pt=s.COLOR_BUFFER_BIT,lt=I.stencilBuffer?s.DEPTH_STENCIL_ATTACHMENT:s.DEPTH_ATTACHMENT,Nt=n.get(I),Rt=T.length>1;if(Rt)for(let Lt=0;Lt<T.length;Lt++)e.bindFramebuffer(s.FRAMEBUFFER,Nt.__webglMultisampledFramebuffer),s.framebufferRenderbuffer(s.FRAMEBUFFER,s.COLOR_ATTACHMENT0+Lt,s.RENDERBUFFER,null),e.bindFramebuffer(s.FRAMEBUFFER,Nt.__webglFramebuffer),s.framebufferTexture2D(s.DRAW_FRAMEBUFFER,s.COLOR_ATTACHMENT0+Lt,s.TEXTURE_2D,null,0);e.bindFramebuffer(s.READ_FRAMEBUFFER,Nt.__webglMultisampledFramebuffer),e.bindFramebuffer(s.DRAW_FRAMEBUFFER,Nt.__webglFramebuffer);for(let Lt=0;Lt<T.length;Lt++){if(I.resolveDepthBuffer&&(I.depthBuffer&&(pt|=s.DEPTH_BUFFER_BIT),I.stencilBuffer&&I.resolveStencilBuffer&&(pt|=s.STENCIL_BUFFER_BIT)),Rt){s.framebufferRenderbuffer(s.READ_FRAMEBUFFER,s.COLOR_ATTACHMENT0,s.RENDERBUFFER,Nt.__webglColorRenderbuffer[Lt]);let Kt=n.get(T[Lt]).__webglTexture;s.framebufferTexture2D(s.DRAW_FRAMEBUFFER,s.COLOR_ATTACHMENT0,s.TEXTURE_2D,Kt,0)}s.blitFramebuffer(0,0,Z,et,0,0,Z,et,pt,s.NEAREST),l===!0&&(Y.length=0,P.length=0,Y.push(s.COLOR_ATTACHMENT0+Lt),I.depthBuffer&&I.resolveDepthBuffer===!1&&(Y.push(lt),P.push(lt),s.invalidateFramebuffer(s.DRAW_FRAMEBUFFER,P)),s.invalidateFramebuffer(s.READ_FRAMEBUFFER,Y))}if(e.bindFramebuffer(s.READ_FRAMEBUFFER,null),e.bindFramebuffer(s.DRAW_FRAMEBUFFER,null),Rt)for(let Lt=0;Lt<T.length;Lt++){e.bindFramebuffer(s.FRAMEBUFFER,Nt.__webglMultisampledFramebuffer),s.framebufferRenderbuffer(s.FRAMEBUFFER,s.COLOR_ATTACHMENT0+Lt,s.RENDERBUFFER,Nt.__webglColorRenderbuffer[Lt]);let Kt=n.get(T[Lt]).__webglTexture;e.bindFramebuffer(s.FRAMEBUFFER,Nt.__webglFramebuffer),s.framebufferTexture2D(s.DRAW_FRAMEBUFFER,s.COLOR_ATTACHMENT0+Lt,s.TEXTURE_2D,Kt,0)}e.bindFramebuffer(s.DRAW_FRAMEBUFFER,Nt.__webglMultisampledFramebuffer)}else if(I.depthBuffer&&I.resolveDepthBuffer===!1&&l){let T=I.stencilBuffer?s.DEPTH_STENCIL_ATTACHMENT:s.DEPTH_ATTACHMENT;s.invalidateFramebuffer(s.DRAW_FRAMEBUFFER,[T])}}}function tt(I){return Math.min(i.maxSamples,I.samples)}function ut(I){let T=n.get(I);return I.samples>0&&t.has("WEBGL_multisampled_render_to_texture")===!0&&T.__useRenderToTexture!==!1}function rt(I){let T=o.render.frame;h.get(I)!==T&&(h.set(I,T),I.update())}function It(I,T){let Z=I.colorSpace,et=I.format,pt=I.type;return I.isCompressedTexture===!0||I.isVideoTexture===!0||Z!==Qi&&Z!==Oi&&(fe.getTransfer(Z)===_e?(et!==cn||pt!==Zn)&&console.warn("THREE.WebGLTextures: sRGB encoded textures have to use RGBAFormat and UnsignedByteType."):console.error("THREE.WebGLTextures: Unsupported texture color space:",Z)),T}function Et(I){return typeof HTMLImageElement<"u"&&I instanceof HTMLImageElement?(c.width=I.naturalWidth||I.width,c.height=I.naturalHeight||I.height):typeof VideoFrame<"u"&&I instanceof VideoFrame?(c.width=I.displayWidth,c.height=I.displayHeight):(c.width=I.width,c.height=I.height),c}this.allocateTextureUnit=F,this.resetTextureUnits=V,this.setTexture2D=$,this.setTexture2DArray=U,this.setTexture3D=B,this.setTextureCube=L,this.rebindTextures=St,this.setupRenderTarget=ft,this.updateRenderTargetMipmap=G,this.updateMultisampleRenderTarget=ht,this.setupDepthRenderbuffer=Q,this.setupFrameBufferTexture=mt,this.useMultisampledRTT=ut}function Sm(s,t){function e(n,i=Oi){let r,o=fe.getTransfer(i);if(n===Zn)return s.UNSIGNED_BYTE;if(n===wh)return s.UNSIGNED_SHORT_4_4_4_4;if(n===Ah)return s.UNSIGNED_SHORT_5_5_5_1;if(n===pf)return s.UNSIGNED_INT_5_9_9_9_REV;if(n===df)return s.BYTE;if(n===ff)return s.SHORT;if(n===qr)return s.UNSIGNED_SHORT;if(n===Th)return s.INT;if(n===Gi)return s.UNSIGNED_INT;if(n===In)return s.FLOAT;if(n===fn)return s.HALF_FLOAT;if(n===mf)return s.ALPHA;if(n===gf)return s.RGB;if(n===cn)return s.RGBA;if(n===xf)return s.LUMINANCE;if(n===vf)return s.LUMINANCE_ALPHA;if(n===js)return s.DEPTH_COMPONENT;if(n===Xi)return s.DEPTH_STENCIL;if(n===Rh)return s.RED;if(n===Ba)return s.RED_INTEGER;if(n===_f)return s.RG;if(n===Ch)return s.RG_INTEGER;if(n===Ph)return s.RGBA_INTEGER;if(n===Xo||n===Yo||n===qo||n===Zo)if(o===_e)if(r=t.get("WEBGL_compressed_texture_s3tc_srgb"),r!==null){if(n===Xo)return r.COMPRESSED_SRGB_S3TC_DXT1_EXT;if(n===Yo)return r.COMPRESSED_SRGB_ALPHA_S3TC_DXT1_EXT;if(n===qo)return r.COMPRESSED_SRGB_ALPHA_S3TC_DXT3_EXT;if(n===Zo)return r.COMPRESSED_SRGB_ALPHA_S3TC_DXT5_EXT}else return null;else if(r=t.get("WEBGL_compressed_texture_s3tc"),r!==null){if(n===Xo)return r.COMPRESSED_RGB_S3TC_DXT1_EXT;if(n===Yo)return r.COMPRESSED_RGBA_S3TC_DXT1_EXT;if(n===qo)return r.COMPRESSED_RGBA_S3TC_DXT3_EXT;if(n===Zo)return r.COMPRESSED_RGBA_S3TC_DXT5_EXT}else return null;if(n===jl||n===Ql||n===$l||n===tc)if(r=t.get("WEBGL_compressed_texture_pvrtc"),r!==null){if(n===jl)return r.COMPRESSED_RGB_PVRTC_4BPPV1_IMG;if(n===Ql)return r.COMPRESSED_RGB_PVRTC_2BPPV1_IMG;if(n===$l)return r.COMPRESSED_RGBA_PVRTC_4BPPV1_IMG;if(n===tc)return r.COMPRESSED_RGBA_PVRTC_2BPPV1_IMG}else return null;if(n===ec||n===nc||n===ic)if(r=t.get("WEBGL_compressed_texture_etc"),r!==null){if(n===ec||n===nc)return o===_e?r.COMPRESSED_SRGB8_ETC2:r.COMPRESSED_RGB8_ETC2;if(n===ic)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ETC2_EAC:r.COMPRESSED_RGBA8_ETC2_EAC}else return null;if(n===sc||n===rc||n===oc||n===ac||n===lc||n===cc||n===hc||n===uc||n===dc||n===fc||n===pc||n===mc||n===gc||n===xc)if(r=t.get("WEBGL_compressed_texture_astc"),r!==null){if(n===sc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_4x4_KHR:r.COMPRESSED_RGBA_ASTC_4x4_KHR;if(n===rc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_5x4_KHR:r.COMPRESSED_RGBA_ASTC_5x4_KHR;if(n===oc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_5x5_KHR:r.COMPRESSED_RGBA_ASTC_5x5_KHR;if(n===ac)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_6x5_KHR:r.COMPRESSED_RGBA_ASTC_6x5_KHR;if(n===lc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_6x6_KHR:r.COMPRESSED_RGBA_ASTC_6x6_KHR;if(n===cc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_8x5_KHR:r.COMPRESSED_RGBA_ASTC_8x5_KHR;if(n===hc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_8x6_KHR:r.COMPRESSED_RGBA_ASTC_8x6_KHR;if(n===uc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_8x8_KHR:r.COMPRESSED_RGBA_ASTC_8x8_KHR;if(n===dc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_10x5_KHR:r.COMPRESSED_RGBA_ASTC_10x5_KHR;if(n===fc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_10x6_KHR:r.COMPRESSED_RGBA_ASTC_10x6_KHR;if(n===pc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_10x8_KHR:r.COMPRESSED_RGBA_ASTC_10x8_KHR;if(n===mc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_10x10_KHR:r.COMPRESSED_RGBA_ASTC_10x10_KHR;if(n===gc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_12x10_KHR:r.COMPRESSED_RGBA_ASTC_12x10_KHR;if(n===xc)return o===_e?r.COMPRESSED_SRGB8_ALPHA8_ASTC_12x12_KHR:r.COMPRESSED_RGBA_ASTC_12x12_KHR}else return null;if(n===Jo||n===vc||n===_c)if(r=t.get("EXT_texture_compression_bptc"),r!==null){if(n===Jo)return o===_e?r.COMPRESSED_SRGB_ALPHA_BPTC_UNORM_EXT:r.COMPRESSED_RGBA_BPTC_UNORM_EXT;if(n===vc)return r.COMPRESSED_RGB_BPTC_SIGNED_FLOAT_EXT;if(n===_c)return r.COMPRESSED_RGB_BPTC_UNSIGNED_FLOAT_EXT}else return null;if(n===yf||n===yc||n===Mc||n===bc)if(r=t.get("EXT_texture_compression_rgtc"),r!==null){if(n===Jo)return r.COMPRESSED_RED_RGTC1_EXT;if(n===yc)return r.COMPRESSED_SIGNED_RED_RGTC1_EXT;if(n===Mc)return r.COMPRESSED_RED_GREEN_RGTC2_EXT;if(n===bc)return r.COMPRESSED_SIGNED_RED_GREEN_RGTC2_EXT}else return null;return n===Wi?s.UNSIGNED_INT_24_8:s[n]!==void 0?s[n]:null}return{convert:e}}var Rc=class extends We{constructor(t=[]){super(),this.isArrayCamera=!0,this.cameras=t}},At=class extends ye{constructor(){super(),this.isGroup=!0,this.type="Group"}},FM={type:"move"},jo=class{constructor(){this._targetRay=null,this._grip=null,this._hand=null}getHandSpace(){return this._hand===null&&(this._hand=new At,this._hand.matrixAutoUpdate=!1,this._hand.visible=!1,this._hand.joints={},this._hand.inputState={pinching:!1}),this._hand}getTargetRaySpace(){return this._targetRay===null&&(this._targetRay=new At,this._targetRay.matrixAutoUpdate=!1,this._targetRay.visible=!1,this._targetRay.hasLinearVelocity=!1,this._targetRay.linearVelocity=new w,this._targetRay.hasAngularVelocity=!1,this._targetRay.angularVelocity=new w),this._targetRay}getGripSpace(){return this._grip===null&&(this._grip=new At,this._grip.matrixAutoUpdate=!1,this._grip.visible=!1,this._grip.hasLinearVelocity=!1,this._grip.linearVelocity=new w,this._grip.hasAngularVelocity=!1,this._grip.angularVelocity=new w),this._grip}dispatchEvent(t){return this._targetRay!==null&&this._targetRay.dispatchEvent(t),this._grip!==null&&this._grip.dispatchEvent(t),this._hand!==null&&this._hand.dispatchEvent(t),this}connect(t){if(t&&t.hand){let e=this._hand;if(e)for(let n of t.hand.values())this._getHandJoint(e,n)}return this.dispatchEvent({type:"connected",data:t}),this}disconnect(t){return this.dispatchEvent({type:"disconnected",data:t}),this._targetRay!==null&&(this._targetRay.visible=!1),this._grip!==null&&(this._grip.visible=!1),this._hand!==null&&(this._hand.visible=!1),this}update(t,e,n){let i=null,r=null,o=null,a=this._targetRay,l=this._grip,c=this._hand;if(t&&e.session.visibilityState!=="visible-blurred"){if(c&&t.hand){o=!0;for(let x of t.hand.values()){let g=e.getJointPose(x,n),p=this._getHandJoint(c,x);g!==null&&(p.matrix.fromArray(g.transform.matrix),p.matrix.decompose(p.position,p.rotation,p.scale),p.matrixWorldNeedsUpdate=!0,p.jointRadius=g.radius),p.visible=g!==null}let h=c.joints["index-finger-tip"],u=c.joints["thumb-tip"],d=h.position.distanceTo(u.position),f=.02,m=.005;c.inputState.pinching&&d>f+m?(c.inputState.pinching=!1,this.dispatchEvent({type:"pinchend",handedness:t.handedness,target:this})):!c.inputState.pinching&&d<=f-m&&(c.inputState.pinching=!0,this.dispatchEvent({type:"pinchstart",handedness:t.handedness,target:this}))}else l!==null&&t.gripSpace&&(r=e.getPose(t.gripSpace,n),r!==null&&(l.matrix.fromArray(r.transform.matrix),l.matrix.decompose(l.position,l.rotation,l.scale),l.matrixWorldNeedsUpdate=!0,r.linearVelocity?(l.hasLinearVelocity=!0,l.linearVelocity.copy(r.linearVelocity)):l.hasLinearVelocity=!1,r.angularVelocity?(l.hasAngularVelocity=!0,l.angularVelocity.copy(r.angularVelocity)):l.hasAngularVelocity=!1));a!==null&&(i=e.getPose(t.targetRaySpace,n),i===null&&r!==null&&(i=r),i!==null&&(a.matrix.fromArray(i.transform.matrix),a.matrix.decompose(a.position,a.rotation,a.scale),a.matrixWorldNeedsUpdate=!0,i.linearVelocity?(a.hasLinearVelocity=!0,a.linearVelocity.copy(i.linearVelocity)):a.hasLinearVelocity=!1,i.angularVelocity?(a.hasAngularVelocity=!0,a.angularVelocity.copy(i.angularVelocity)):a.hasAngularVelocity=!1,this.dispatchEvent(FM)))}return a!==null&&(a.visible=i!==null),l!==null&&(l.visible=r!==null),c!==null&&(c.visible=o!==null),this}_getHandJoint(t,e){if(t.joints[e.jointName]===void 0){let n=new At;n.matrixAutoUpdate=!1,n.visible=!1,t.joints[e.jointName]=n,t.add(n)}return t.joints[e.jointName]}},BM=`
void main() {

	gl_Position = vec4( position, 1.0 );

}`,zM=`
uniform sampler2DArray depthColor;
uniform float depthWidth;
uniform float depthHeight;

void main() {

	vec2 coord = vec2( gl_FragCoord.x / depthWidth, gl_FragCoord.y / depthHeight );

	if ( coord.x >= 1.0 ) {

		gl_FragDepth = texture( depthColor, vec3( coord.x - 1.0, coord.y, 1 ) ).r;

	} else {

		gl_FragDepth = texture( depthColor, vec3( coord.x, coord.y, 0 ) ).r;

	}

}`,ld=class{constructor(){this.texture=null,this.mesh=null,this.depthNear=0,this.depthFar=0}init(t,e,n){if(this.texture===null){let i=new $e,r=t.properties.get(i);r.__webglTexture=e.texture,(e.depthNear!=n.depthNear||e.depthFar!=n.depthFar)&&(this.depthNear=e.depthNear,this.depthFar=e.depthFar),this.texture=i}}getMesh(t){if(this.texture!==null&&this.mesh===null){let e=t.cameras[0].viewport,n=new Te({vertexShader:BM,fragmentShader:zM,uniforms:{depthColor:{value:this.texture},depthWidth:{value:e.z},depthHeight:{value:e.w}}});this.mesh=new zt(new Xe(20,20),n)}return this.mesh}reset(){this.texture=null,this.mesh=null}getDepthTexture(){return this.texture}},cd=class extends Jn{constructor(t,e){super();let n=this,i=null,r=1,o=null,a="local-floor",l=1,c=null,h=null,u=null,d=null,f=null,m=null,x=new ld,g=e.getContextAttributes(),p=null,y=null,_=[],v=[],R=new nt,E=null,A=new We;A.viewport=new me;let C=new We;C.viewport=new me;let S=[A,C],M=new Rc,D=null,V=null;this.cameraAutoUpdate=!0,this.enabled=!1,this.isPresenting=!1,this.getController=function(q){let at=_[q];return at===void 0&&(at=new jo,_[q]=at),at.getTargetRaySpace()},this.getControllerGrip=function(q){let at=_[q];return at===void 0&&(at=new jo,_[q]=at),at.getGripSpace()},this.getHand=function(q){let at=_[q];return at===void 0&&(at=new jo,_[q]=at),at.getHandSpace()};function F(q){let at=v.indexOf(q.inputSource);if(at===-1)return;let mt=_[at];mt!==void 0&&(mt.update(q.inputSource,q.frame,c||o),mt.dispatchEvent({type:q.type,data:q.inputSource}))}function K(){i.removeEventListener("select",F),i.removeEventListener("selectstart",F),i.removeEventListener("selectend",F),i.removeEventListener("squeeze",F),i.removeEventListener("squeezestart",F),i.removeEventListener("squeezeend",F),i.removeEventListener("end",K),i.removeEventListener("inputsourceschange",$);for(let q=0;q<_.length;q++){let at=v[q];at!==null&&(v[q]=null,_[q].disconnect(at))}D=null,V=null,x.reset(),t.setRenderTarget(p),f=null,d=null,u=null,i=null,y=null,_t.stop(),n.isPresenting=!1,t.setPixelRatio(E),t.setSize(R.width,R.height,!1),n.dispatchEvent({type:"sessionend"})}this.setFramebufferScaleFactor=function(q){r=q,n.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change framebuffer scale while presenting.")},this.setReferenceSpaceType=function(q){a=q,n.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change reference space type while presenting.")},this.getReferenceSpace=function(){return c||o},this.setReferenceSpace=function(q){c=q},this.getBaseLayer=function(){return d!==null?d:f},this.getBinding=function(){return u},this.getFrame=function(){return m},this.getSession=function(){return i},this.setSession=async function(q){if(i=q,i!==null){if(p=t.getRenderTarget(),i.addEventListener("select",F),i.addEventListener("selectstart",F),i.addEventListener("selectend",F),i.addEventListener("squeeze",F),i.addEventListener("squeezestart",F),i.addEventListener("squeezeend",F),i.addEventListener("end",K),i.addEventListener("inputsourceschange",$),g.xrCompatible!==!0&&await e.makeXRCompatible(),E=t.getPixelRatio(),t.getSize(R),i.renderState.layers===void 0){let at={antialias:g.antialias,alpha:!0,depth:g.depth,stencil:g.stencil,framebufferScaleFactor:r};f=new XRWebGLLayer(i,e,at),i.updateRenderState({baseLayer:f}),t.setPixelRatio(1),t.setSize(f.framebufferWidth,f.framebufferHeight,!1),y=new Ue(f.framebufferWidth,f.framebufferHeight,{format:cn,type:Zn,colorSpace:t.outputColorSpace,stencilBuffer:g.stencil})}else{let at=null,mt=null,ct=null;g.depth&&(ct=g.stencil?e.DEPTH24_STENCIL8:e.DEPTH_COMPONENT24,at=g.stencil?Xi:js,mt=g.stencil?Wi:Gi);let yt={colorFormat:e.RGBA8,depthFormat:ct,scaleFactor:r};u=new XRWebGLBinding(i,e),d=u.createProjectionLayer(yt),i.updateRenderState({layers:[d]}),t.setPixelRatio(1),t.setSize(d.textureWidth,d.textureHeight,!1),y=new Ue(d.textureWidth,d.textureHeight,{format:cn,type:Zn,depthTexture:new ir(d.textureWidth,d.textureHeight,mt,void 0,void 0,void 0,void 0,void 0,void 0,at),stencilBuffer:g.stencil,colorSpace:t.outputColorSpace,samples:g.antialias?4:0,resolveDepthBuffer:d.ignoreDepthValues===!1})}y.isXRRenderTarget=!0,this.setFoveation(l),c=null,o=await i.requestReferenceSpace(a),_t.setContext(i),_t.start(),n.isPresenting=!0,n.dispatchEvent({type:"sessionstart"})}},this.getEnvironmentBlendMode=function(){if(i!==null)return i.environmentBlendMode},this.getDepthTexture=function(){return x.getDepthTexture()};function $(q){for(let at=0;at<q.removed.length;at++){let mt=q.removed[at],ct=v.indexOf(mt);ct>=0&&(v[ct]=null,_[ct].disconnect(mt))}for(let at=0;at<q.added.length;at++){let mt=q.added[at],ct=v.indexOf(mt);if(ct===-1){for(let Q=0;Q<_.length;Q++)if(Q>=v.length){v.push(mt),ct=Q;break}else if(v[Q]===null){v[Q]=mt,ct=Q;break}if(ct===-1)break}let yt=_[ct];yt&&yt.connect(mt)}}let U=new w,B=new w;function L(q,at,mt){U.setFromMatrixPosition(at.matrixWorld),B.setFromMatrixPosition(mt.matrixWorld);let ct=U.distanceTo(B),yt=at.projectionMatrix.elements,Q=mt.projectionMatrix.elements,St=yt[14]/(yt[10]-1),ft=yt[14]/(yt[10]+1),G=(yt[9]+1)/yt[5],Y=(yt[9]-1)/yt[5],P=(yt[8]-1)/yt[0],ht=(Q[8]+1)/Q[0],tt=St*P,ut=St*ht,rt=ct/(-P+ht),It=rt*-P;if(at.matrixWorld.decompose(q.position,q.quaternion,q.scale),q.translateX(It),q.translateZ(rt),q.matrixWorld.compose(q.position,q.quaternion,q.scale),q.matrixWorldInverse.copy(q.matrixWorld).invert(),yt[10]===-1)q.projectionMatrix.copy(at.projectionMatrix),q.projectionMatrixInverse.copy(at.projectionMatrixInverse);else{let Et=St+rt,I=ft+rt,T=tt-It,Z=ut+(ct-It),et=G*ft/I*Et,pt=Y*ft/I*Et;q.projectionMatrix.makePerspective(T,Z,et,pt,Et,I),q.projectionMatrixInverse.copy(q.projectionMatrix).invert()}}function J(q,at){at===null?q.matrixWorld.copy(q.matrix):q.matrixWorld.multiplyMatrices(at.matrixWorld,q.matrix),q.matrixWorldInverse.copy(q.matrixWorld).invert()}this.updateCamera=function(q){if(i===null)return;let at=q.near,mt=q.far;x.texture!==null&&(x.depthNear>0&&(at=x.depthNear),x.depthFar>0&&(mt=x.depthFar)),M.near=C.near=A.near=at,M.far=C.far=A.far=mt,(D!==M.near||V!==M.far)&&(i.updateRenderState({depthNear:M.near,depthFar:M.far}),D=M.near,V=M.far),A.layers.mask=q.layers.mask|2,C.layers.mask=q.layers.mask|4,M.layers.mask=A.layers.mask|C.layers.mask;let ct=q.parent,yt=M.cameras;J(M,ct);for(let Q=0;Q<yt.length;Q++)J(yt[Q],ct);yt.length===2?L(M,A,C):M.projectionMatrix.copy(A.projectionMatrix),st(q,M,ct)};function st(q,at,mt){mt===null?q.matrix.copy(at.matrixWorld):(q.matrix.copy(mt.matrixWorld),q.matrix.invert(),q.matrix.multiply(at.matrixWorld)),q.matrix.decompose(q.position,q.quaternion,q.scale),q.updateMatrixWorld(!0),q.projectionMatrix.copy(at.projectionMatrix),q.projectionMatrixInverse.copy(at.projectionMatrixInverse),q.isPerspectiveCamera&&(q.fov=Zr*2*Math.atan(1/q.projectionMatrix.elements[5]),q.zoom=1)}this.getCamera=function(){return M},this.getFoveation=function(){if(!(d===null&&f===null))return l},this.setFoveation=function(q){l=q,d!==null&&(d.fixedFoveation=q),f!==null&&f.fixedFoveation!==void 0&&(f.fixedFoveation=q)},this.hasDepthSensing=function(){return x.texture!==null},this.getDepthSensingMesh=function(){return x.getMesh(M)};let j=null;function dt(q,at){if(h=at.getViewerPose(c||o),m=at,h!==null){let mt=h.views;f!==null&&(t.setRenderTargetFramebuffer(y,f.framebuffer),t.setRenderTarget(y));let ct=!1;mt.length!==M.cameras.length&&(M.cameras.length=0,ct=!0);for(let Q=0;Q<mt.length;Q++){let St=mt[Q],ft=null;if(f!==null)ft=f.getViewport(St);else{let Y=u.getViewSubImage(d,St);ft=Y.viewport,Q===0&&(t.setRenderTargetTextures(y,Y.colorTexture,d.ignoreDepthValues?void 0:Y.depthStencilTexture),t.setRenderTarget(y))}let G=S[Q];G===void 0&&(G=new We,G.layers.enable(Q),G.viewport=new me,S[Q]=G),G.matrix.fromArray(St.transform.matrix),G.matrix.decompose(G.position,G.quaternion,G.scale),G.projectionMatrix.fromArray(St.projectionMatrix),G.projectionMatrixInverse.copy(G.projectionMatrix).invert(),G.viewport.set(ft.x,ft.y,ft.width,ft.height),Q===0&&(M.matrix.copy(G.matrix),M.matrix.decompose(M.position,M.quaternion,M.scale)),ct===!0&&M.cameras.push(G)}let yt=i.enabledFeatures;if(yt&&yt.includes("depth-sensing")){let Q=u.getDepthInformation(mt[0]);Q&&Q.isValid&&Q.texture&&x.init(t,Q,i.renderState)}}for(let mt=0;mt<_.length;mt++){let ct=v[mt],yt=_[mt];ct!==null&&yt!==void 0&&yt.update(ct,at,c||o)}j&&j(q,at),at.detectedPlanes&&n.dispatchEvent({type:"planesdetected",data:at}),m=null}let _t=new vm;_t.setAnimationLoop(dt),this.setAnimationLoop=function(q){j=q},this.dispose=function(){}}},Os=new kn,kM=new Xt;function HM(s,t){function e(g,p){g.matrixAutoUpdate===!0&&g.updateMatrix(),p.value.copy(g.matrix)}function n(g,p){p.color.getRGB(g.fogColor.value,xm(s)),p.isFog?(g.fogNear.value=p.near,g.fogFar.value=p.far):p.isFogExp2&&(g.fogDensity.value=p.density)}function i(g,p,y,_,v){p.isMeshBasicMaterial||p.isMeshLambertMaterial?r(g,p):p.isMeshToonMaterial?(r(g,p),u(g,p)):p.isMeshPhongMaterial?(r(g,p),h(g,p)):p.isMeshStandardMaterial?(r(g,p),d(g,p),p.isMeshPhysicalMaterial&&f(g,p,v)):p.isMeshMatcapMaterial?(r(g,p),m(g,p)):p.isMeshDepthMaterial?r(g,p):p.isMeshDistanceMaterial?(r(g,p),x(g,p)):p.isMeshNormalMaterial?r(g,p):p.isLineBasicMaterial?(o(g,p),p.isLineDashedMaterial&&a(g,p)):p.isPointsMaterial?l(g,p,y,_):p.isSpriteMaterial?c(g,p):p.isShadowMaterial?(g.color.value.copy(p.color),g.opacity.value=p.opacity):p.isShaderMaterial&&(p.uniformsNeedUpdate=!1)}function r(g,p){g.opacity.value=p.opacity,p.color&&g.diffuse.value.copy(p.color),p.emissive&&g.emissive.value.copy(p.emissive).multiplyScalar(p.emissiveIntensity),p.map&&(g.map.value=p.map,e(p.map,g.mapTransform)),p.alphaMap&&(g.alphaMap.value=p.alphaMap,e(p.alphaMap,g.alphaMapTransform)),p.bumpMap&&(g.bumpMap.value=p.bumpMap,e(p.bumpMap,g.bumpMapTransform),g.bumpScale.value=p.bumpScale,p.side===hn&&(g.bumpScale.value*=-1)),p.normalMap&&(g.normalMap.value=p.normalMap,e(p.normalMap,g.normalMapTransform),g.normalScale.value.copy(p.normalScale),p.side===hn&&g.normalScale.value.negate()),p.displacementMap&&(g.displacementMap.value=p.displacementMap,e(p.displacementMap,g.displacementMapTransform),g.displacementScale.value=p.displacementScale,g.displacementBias.value=p.displacementBias),p.emissiveMap&&(g.emissiveMap.value=p.emissiveMap,e(p.emissiveMap,g.emissiveMapTransform)),p.specularMap&&(g.specularMap.value=p.specularMap,e(p.specularMap,g.specularMapTransform)),p.alphaTest>0&&(g.alphaTest.value=p.alphaTest);let y=t.get(p),_=y.envMap,v=y.envMapRotation;_&&(g.envMap.value=_,Os.copy(v),Os.x*=-1,Os.y*=-1,Os.z*=-1,_.isCubeTexture&&_.isRenderTargetTexture===!1&&(Os.y*=-1,Os.z*=-1),g.envMapRotation.value.setFromMatrix4(kM.makeRotationFromEuler(Os)),g.flipEnvMap.value=_.isCubeTexture&&_.isRenderTargetTexture===!1?-1:1,g.reflectivity.value=p.reflectivity,g.ior.value=p.ior,g.refractionRatio.value=p.refractionRatio),p.lightMap&&(g.lightMap.value=p.lightMap,g.lightMapIntensity.value=p.lightMapIntensity,e(p.lightMap,g.lightMapTransform)),p.aoMap&&(g.aoMap.value=p.aoMap,g.aoMapIntensity.value=p.aoMapIntensity,e(p.aoMap,g.aoMapTransform))}function o(g,p){g.diffuse.value.copy(p.color),g.opacity.value=p.opacity,p.map&&(g.map.value=p.map,e(p.map,g.mapTransform))}function a(g,p){g.dashSize.value=p.dashSize,g.totalSize.value=p.dashSize+p.gapSize,g.scale.value=p.scale}function l(g,p,y,_){g.diffuse.value.copy(p.color),g.opacity.value=p.opacity,g.size.value=p.size*y,g.scale.value=_*.5,p.map&&(g.map.value=p.map,e(p.map,g.uvTransform)),p.alphaMap&&(g.alphaMap.value=p.alphaMap,e(p.alphaMap,g.alphaMapTransform)),p.alphaTest>0&&(g.alphaTest.value=p.alphaTest)}function c(g,p){g.diffuse.value.copy(p.color),g.opacity.value=p.opacity,g.rotation.value=p.rotation,p.map&&(g.map.value=p.map,e(p.map,g.mapTransform)),p.alphaMap&&(g.alphaMap.value=p.alphaMap,e(p.alphaMap,g.alphaMapTransform)),p.alphaTest>0&&(g.alphaTest.value=p.alphaTest)}function h(g,p){g.specular.value.copy(p.specular),g.shininess.value=Math.max(p.shininess,1e-4)}function u(g,p){p.gradientMap&&(g.gradientMap.value=p.gradientMap)}function d(g,p){g.metalness.value=p.metalness,p.metalnessMap&&(g.metalnessMap.value=p.metalnessMap,e(p.metalnessMap,g.metalnessMapTransform)),g.roughness.value=p.roughness,p.roughnessMap&&(g.roughnessMap.value=p.roughnessMap,e(p.roughnessMap,g.roughnessMapTransform)),p.envMap&&(g.envMapIntensity.value=p.envMapIntensity)}function f(g,p,y){g.ior.value=p.ior,p.sheen>0&&(g.sheenColor.value.copy(p.sheenColor).multiplyScalar(p.sheen),g.sheenRoughness.value=p.sheenRoughness,p.sheenColorMap&&(g.sheenColorMap.value=p.sheenColorMap,e(p.sheenColorMap,g.sheenColorMapTransform)),p.sheenRoughnessMap&&(g.sheenRoughnessMap.value=p.sheenRoughnessMap,e(p.sheenRoughnessMap,g.sheenRoughnessMapTransform))),p.clearcoat>0&&(g.clearcoat.value=p.clearcoat,g.clearcoatRoughness.value=p.clearcoatRoughness,p.clearcoatMap&&(g.clearcoatMap.value=p.clearcoatMap,e(p.clearcoatMap,g.clearcoatMapTransform)),p.clearcoatRoughnessMap&&(g.clearcoatRoughnessMap.value=p.clearcoatRoughnessMap,e(p.clearcoatRoughnessMap,g.clearcoatRoughnessMapTransform)),p.clearcoatNormalMap&&(g.clearcoatNormalMap.value=p.clearcoatNormalMap,e(p.clearcoatNormalMap,g.clearcoatNormalMapTransform),g.clearcoatNormalScale.value.copy(p.clearcoatNormalScale),p.side===hn&&g.clearcoatNormalScale.value.negate())),p.dispersion>0&&(g.dispersion.value=p.dispersion),p.iridescence>0&&(g.iridescence.value=p.iridescence,g.iridescenceIOR.value=p.iridescenceIOR,g.iridescenceThicknessMinimum.value=p.iridescenceThicknessRange[0],g.iridescenceThicknessMaximum.value=p.iridescenceThicknessRange[1],p.iridescenceMap&&(g.iridescenceMap.value=p.iridescenceMap,e(p.iridescenceMap,g.iridescenceMapTransform)),p.iridescenceThicknessMap&&(g.iridescenceThicknessMap.value=p.iridescenceThicknessMap,e(p.iridescenceThicknessMap,g.iridescenceThicknessMapTransform))),p.transmission>0&&(g.transmission.value=p.transmission,g.transmissionSamplerMap.value=y.texture,g.transmissionSamplerSize.value.set(y.width,y.height),p.transmissionMap&&(g.transmissionMap.value=p.transmissionMap,e(p.transmissionMap,g.transmissionMapTransform)),g.thickness.value=p.thickness,p.thicknessMap&&(g.thicknessMap.value=p.thicknessMap,e(p.thicknessMap,g.thicknessMapTransform)),g.attenuationDistance.value=p.attenuationDistance,g.attenuationColor.value.copy(p.attenuationColor)),p.anisotropy>0&&(g.anisotropyVector.value.set(p.anisotropy*Math.cos(p.anisotropyRotation),p.anisotropy*Math.sin(p.anisotropyRotation)),p.anisotropyMap&&(g.anisotropyMap.value=p.anisotropyMap,e(p.anisotropyMap,g.anisotropyMapTransform))),g.specularIntensity.value=p.specularIntensity,g.specularColor.value.copy(p.specularColor),p.specularColorMap&&(g.specularColorMap.value=p.specularColorMap,e(p.specularColorMap,g.specularColorMapTransform)),p.specularIntensityMap&&(g.specularIntensityMap.value=p.specularIntensityMap,e(p.specularIntensityMap,g.specularIntensityMapTransform))}function m(g,p){p.matcap&&(g.matcap.value=p.matcap)}function x(g,p){let y=t.get(p).light;g.referencePosition.value.setFromMatrixPosition(y.matrixWorld),g.nearDistance.value=y.shadow.camera.near,g.farDistance.value=y.shadow.camera.far}return{refreshFogUniforms:n,refreshMaterialUniforms:i}}function VM(s,t,e,n){let i={},r={},o=[],a=s.getParameter(s.MAX_UNIFORM_BUFFER_BINDINGS);function l(y,_){let v=_.program;n.uniformBlockBinding(y,v)}function c(y,_){let v=i[y.id];v===void 0&&(m(y),v=h(y),i[y.id]=v,y.addEventListener("dispose",g));let R=_.program;n.updateUBOMapping(y,R);let E=t.render.frame;r[y.id]!==E&&(d(y),r[y.id]=E)}function h(y){let _=u();y.__bindingPointIndex=_;let v=s.createBuffer(),R=y.__size,E=y.usage;return s.bindBuffer(s.UNIFORM_BUFFER,v),s.bufferData(s.UNIFORM_BUFFER,R,E),s.bindBuffer(s.UNIFORM_BUFFER,null),s.bindBufferBase(s.UNIFORM_BUFFER,_,v),v}function u(){for(let y=0;y<a;y++)if(o.indexOf(y)===-1)return o.push(y),y;return console.error("THREE.WebGLRenderer: Maximum number of simultaneously usable uniforms groups reached."),0}function d(y){let _=i[y.id],v=y.uniforms,R=y.__cache;s.bindBuffer(s.UNIFORM_BUFFER,_);for(let E=0,A=v.length;E<A;E++){let C=Array.isArray(v[E])?v[E]:[v[E]];for(let S=0,M=C.length;S<M;S++){let D=C[S];if(f(D,E,S,R)===!0){let V=D.__offset,F=Array.isArray(D.value)?D.value:[D.value],K=0;for(let $=0;$<F.length;$++){let U=F[$],B=x(U);typeof U=="number"||typeof U=="boolean"?(D.__data[0]=U,s.bufferSubData(s.UNIFORM_BUFFER,V+K,D.__data)):U.isMatrix3?(D.__data[0]=U.elements[0],D.__data[1]=U.elements[1],D.__data[2]=U.elements[2],D.__data[3]=0,D.__data[4]=U.elements[3],D.__data[5]=U.elements[4],D.__data[6]=U.elements[5],D.__data[7]=0,D.__data[8]=U.elements[6],D.__data[9]=U.elements[7],D.__data[10]=U.elements[8],D.__data[11]=0):(U.toArray(D.__data,K),K+=B.storage/Float32Array.BYTES_PER_ELEMENT)}s.bufferSubData(s.UNIFORM_BUFFER,V,D.__data)}}}s.bindBuffer(s.UNIFORM_BUFFER,null)}function f(y,_,v,R){let E=y.value,A=_+"_"+v;if(R[A]===void 0)return typeof E=="number"||typeof E=="boolean"?R[A]=E:R[A]=E.clone(),!0;{let C=R[A];if(typeof E=="number"||typeof E=="boolean"){if(C!==E)return R[A]=E,!0}else if(C.equals(E)===!1)return C.copy(E),!0}return!1}function m(y){let _=y.uniforms,v=0,R=16;for(let A=0,C=_.length;A<C;A++){let S=Array.isArray(_[A])?_[A]:[_[A]];for(let M=0,D=S.length;M<D;M++){let V=S[M],F=Array.isArray(V.value)?V.value:[V.value];for(let K=0,$=F.length;K<$;K++){let U=F[K],B=x(U),L=v%R,J=L%B.boundary,st=L+J;v+=J,st!==0&&R-st<B.storage&&(v+=R-st),V.__data=new Float32Array(B.storage/Float32Array.BYTES_PER_ELEMENT),V.__offset=v,v+=B.storage}}}let E=v%R;return E>0&&(v+=R-E),y.__size=v,y.__cache={},this}function x(y){let _={boundary:0,storage:0};return typeof y=="number"||typeof y=="boolean"?(_.boundary=4,_.storage=4):y.isVector2?(_.boundary=8,_.storage=8):y.isVector3||y.isColor?(_.boundary=16,_.storage=12):y.isVector4?(_.boundary=16,_.storage=16):y.isMatrix3?(_.boundary=48,_.storage=48):y.isMatrix4?(_.boundary=64,_.storage=64):y.isTexture?console.warn("THREE.WebGLRenderer: Texture samplers can not be part of an uniforms group."):console.warn("THREE.WebGLRenderer: Unsupported uniform value type.",y),_}function g(y){let _=y.target;_.removeEventListener("dispose",g);let v=o.indexOf(_.__bindingPointIndex);o.splice(v,1),s.deleteBuffer(i[_.id]),delete i[_.id],delete r[_.id]}function p(){for(let y in i)s.deleteBuffer(i[y]);o=[],i={},r={}}return{bind:l,update:c,dispose:p}}var pa=class{constructor(t={}){let{canvas:e=mm(),context:n=null,depth:i=!0,stencil:r=!1,alpha:o=!1,antialias:a=!1,premultipliedAlpha:l=!0,preserveDrawingBuffer:c=!1,powerPreference:h="default",failIfMajorPerformanceCaveat:u=!1,reverseDepthBuffer:d=!1}=t;this.isWebGLRenderer=!0;let f;if(n!==null){if(typeof WebGLRenderingContext<"u"&&n instanceof WebGLRenderingContext)throw new Error("THREE.WebGLRenderer: WebGL 1 is not supported since r163.");f=n.getContextAttributes().alpha}else f=o;let m=new Uint32Array(4),x=new Int32Array(4),g=null,p=null,y=[],_=[];this.domElement=e,this.debug={checkShaderErrors:!0,onShaderError:null},this.autoClear=!0,this.autoClearColor=!0,this.autoClearDepth=!0,this.autoClearStencil=!0,this.sortObjects=!0,this.clippingPlanes=[],this.localClippingEnabled=!1,this._outputColorSpace=ke,this.toneMapping=ki,this.toneMappingExposure=1;let v=this,R=!1,E=0,A=0,C=null,S=-1,M=null,D=new me,V=new me,F=null,K=new Mt(0),$=0,U=e.width,B=e.height,L=1,J=null,st=null,j=new me(0,0,U,B),dt=new me(0,0,U,B),_t=!1,q=new er,at=!1,mt=!1,ct=new Xt,yt=new Xt,Q=new w,St=new me,ft={background:null,fog:null,environment:null,overrideMaterial:null,isScene:!0},G=!1;function Y(){return C===null?L:1}let P=n;function ht(b,N){return e.getContext(b,N)}try{let b={alpha:!0,depth:i,stencil:r,antialias:a,premultipliedAlpha:l,preserveDrawingBuffer:c,powerPreference:h,failIfMajorPerformanceCaveat:u};if("setAttribute"in e&&e.setAttribute("data-engine","three.js r170"),e.addEventListener("webglcontextlost",gt,!1),e.addEventListener("webglcontextrestored",Ft,!1),e.addEventListener("webglcontextcreationerror",Bt,!1),P===null){let N="webgl2";if(P=ht(N,b),P===null)throw ht(N)?new Error("Error creating WebGL context with your selected attributes."):new Error("Error creating WebGL context.")}}catch(b){throw console.error("THREE.WebGLRenderer: "+b.message),b}let tt,ut,rt,It,Et,I,T,Z,et,pt,lt,Nt,Rt,Lt,Kt,vt,Ot,Jt,jt,Vt,he,Qt,ue,H;function wt(){tt=new ey(P),tt.init(),Qt=new Sm(P,tt),ut=new J1(P,tt,t,Qt),rt=new PM(P,tt),ut.reverseDepthBuffer&&d&&rt.buffers.depth.setReversed(!0),It=new sy(P),Et=new xM,I=new OM(P,tt,rt,Et,ut,Qt,It),T=new j1(v),Z=new ty(v),et=new uv(P),ue=new q1(P,et),pt=new ny(P,et,It,ue),lt=new oy(P,pt,et,It),jt=new ry(P,ut,I),vt=new K1(Et),Nt=new gM(v,T,Z,tt,ut,ue,vt),Rt=new HM(v,Et),Lt=new _M,Kt=new TM(tt),Jt=new Y1(v,T,Z,rt,lt,f,l),Ot=new RM(v,lt,ut),H=new VM(P,It,ut,rt),Vt=new Z1(P,tt,It),he=new iy(P,tt,It),It.programs=Nt.programs,v.capabilities=ut,v.extensions=tt,v.properties=Et,v.renderLists=Lt,v.shadowMap=Ot,v.state=rt,v.info=It}wt();let it=new cd(v,P);this.xr=it,this.getContext=function(){return P},this.getContextAttributes=function(){return P.getContextAttributes()},this.forceContextLoss=function(){let b=tt.get("WEBGL_lose_context");b&&b.loseContext()},this.forceContextRestore=function(){let b=tt.get("WEBGL_lose_context");b&&b.restoreContext()},this.getPixelRatio=function(){return L},this.setPixelRatio=function(b){b!==void 0&&(L=b,this.setSize(U,B,!1))},this.getSize=function(b){return b.set(U,B)},this.setSize=function(b,N,X=!0){if(it.isPresenting){console.warn("THREE.WebGLRenderer: Can't change size while VR device is presenting.");return}U=b,B=N,e.width=Math.floor(b*L),e.height=Math.floor(N*L),X===!0&&(e.style.width=b+"px",e.style.height=N+"px"),this.setViewport(0,0,b,N)},this.getDrawingBufferSize=function(b){return b.set(U*L,B*L).floor()},this.setDrawingBufferSize=function(b,N,X){U=b,B=N,L=X,e.width=Math.floor(b*X),e.height=Math.floor(N*X),this.setViewport(0,0,b,N)},this.getCurrentViewport=function(b){return b.copy(D)},this.getViewport=function(b){return b.copy(j)},this.setViewport=function(b,N,X,W){b.isVector4?j.set(b.x,b.y,b.z,b.w):j.set(b,N,X,W),rt.viewport(D.copy(j).multiplyScalar(L).round())},this.getScissor=function(b){return b.copy(dt)},this.setScissor=function(b,N,X,W){b.isVector4?dt.set(b.x,b.y,b.z,b.w):dt.set(b,N,X,W),rt.scissor(V.copy(dt).multiplyScalar(L).round())},this.getScissorTest=function(){return _t},this.setScissorTest=function(b){rt.setScissorTest(_t=b)},this.setOpaqueSort=function(b){J=b},this.setTransparentSort=function(b){st=b},this.getClearColor=function(b){return b.copy(Jt.getClearColor())},this.setClearColor=function(){Jt.setClearColor.apply(Jt,arguments)},this.getClearAlpha=function(){return Jt.getClearAlpha()},this.setClearAlpha=function(){Jt.setClearAlpha.apply(Jt,arguments)},this.clear=function(b=!0,N=!0,X=!0){let W=0;if(b){let k=!1;if(C!==null){let bt=C.texture.format;k=bt===Ph||bt===Ch||bt===Ba}if(k){let bt=C.texture.type,Ct=bt===Zn||bt===Gi||bt===qr||bt===Wi||bt===wh||bt===Ah,Wt=Jt.getClearColor(),Yt=Jt.getClearAlpha(),ie=Wt.r,oe=Wt.g,qt=Wt.b;Ct?(m[0]=ie,m[1]=oe,m[2]=qt,m[3]=Yt,P.clearBufferuiv(P.COLOR,0,m)):(x[0]=ie,x[1]=oe,x[2]=qt,x[3]=Yt,P.clearBufferiv(P.COLOR,0,x))}else W|=P.COLOR_BUFFER_BIT}N&&(W|=P.DEPTH_BUFFER_BIT),X&&(W|=P.STENCIL_BUFFER_BIT,this.state.buffers.stencil.setMask(4294967295)),P.clear(W)},this.clearColor=function(){this.clear(!0,!1,!1)},this.clearDepth=function(){this.clear(!1,!0,!1)},this.clearStencil=function(){this.clear(!1,!1,!0)},this.dispose=function(){e.removeEventListener("webglcontextlost",gt,!1),e.removeEventListener("webglcontextrestored",Ft,!1),e.removeEventListener("webglcontextcreationerror",Bt,!1),Lt.dispose(),Kt.dispose(),Et.dispose(),T.dispose(),Z.dispose(),lt.dispose(),ue.dispose(),H.dispose(),Nt.dispose(),it.dispose(),it.removeEventListener("sessionstart",_r),it.removeEventListener("sessionend",as),Qn.stop()};function gt(b){b.preventDefault(),console.log("THREE.WebGLRenderer: Context Lost."),R=!0}function Ft(){console.log("THREE.WebGLRenderer: Context Restored."),R=!1;let b=It.autoReset,N=Ot.enabled,X=Ot.autoUpdate,W=Ot.needsUpdate,k=Ot.type;wt(),It.autoReset=b,Ot.enabled=N,Ot.autoUpdate=X,Ot.needsUpdate=W,Ot.type=k}function Bt(b){console.error("THREE.WebGLRenderer: A WebGL context could not be created. Reason: ",b.statusMessage)}function ne(b){let N=b.target;N.removeEventListener("dispose",ne),Ie(N)}function Ie(b){Re(b),Et.remove(b)}function Re(b){let N=Et.get(b).programs;N!==void 0&&(N.forEach(function(X){Nt.releaseProgram(X)}),b.isShaderMaterial&&Nt.releaseShaderCache(b))}this.renderBufferDirect=function(b,N,X,W,k,bt){N===null&&(N=ft);let Ct=k.isMesh&&k.matrixWorld.determinant()<0,Wt=jf(b,N,X,W,k);rt.setMaterial(W,Ct);let Yt=X.index,ie=1;if(W.wireframe===!0){if(Yt=pt.getWireframeAttribute(X),Yt===void 0)return;ie=2}let oe=X.drawRange,qt=X.attributes.position,xe=oe.start*ie,Ce=(oe.start+oe.count)*ie;bt!==null&&(xe=Math.max(xe,bt.start*ie),Ce=Math.min(Ce,(bt.start+bt.count)*ie)),Yt!==null?(xe=Math.max(xe,0),Ce=Math.min(Ce,Yt.count)):qt!=null&&(xe=Math.max(xe,0),Ce=Math.min(Ce,qt.count));let De=Ce-xe;if(De<0||De===1/0)return;ue.setup(k,W,Wt,X,Yt);let Rn,Me=Vt;if(Yt!==null&&(Rn=et.get(Yt),Me=he,Me.setIndex(Rn)),k.isMesh)W.wireframe===!0?(rt.setLineWidth(W.wireframeLinewidth*Y()),Me.setMode(P.LINES)):Me.setMode(P.TRIANGLES);else if(k.isLine){let Zt=W.linewidth;Zt===void 0&&(Zt=1),rt.setLineWidth(Zt*Y()),k.isLineSegments?Me.setMode(P.LINES):k.isLineLoop?Me.setMode(P.LINE_LOOP):Me.setMode(P.LINE_STRIP)}else k.isPoints?Me.setMode(P.POINTS):k.isSprite&&Me.setMode(P.TRIANGLES);if(k.isBatchedMesh)if(k._multiDrawInstances!==null)Me.renderMultiDrawInstances(k._multiDrawStarts,k._multiDrawCounts,k._multiDrawCount,k._multiDrawInstances);else if(tt.get("WEBGL_multi_draw"))Me.renderMultiDraw(k._multiDrawStarts,k._multiDrawCounts,k._multiDrawCount);else{let Zt=k._multiDrawStarts,Ci=k._multiDrawCounts,be=k._multiDrawCount,$n=Yt?et.get(Yt).bytesPerElement:1,Mr=Et.get(W).currentProgram.getUniforms();for(let On=0;On<be;On++)Mr.setValue(P,"_gl_DrawID",On),Me.render(Zt[On]/$n,Ci[On])}else if(k.isInstancedMesh)Me.renderInstances(xe,De,k.count);else if(X.isInstancedBufferGeometry){let Zt=X._maxInstanceCount!==void 0?X._maxInstanceCount:1/0,Ci=Math.min(X.instanceCount,Zt);Me.renderInstances(xe,De,Ci)}else Me.render(xe,De)};function ve(b,N,X){b.transparent===!0&&b.side===tn&&b.forceSinglePass===!1?(b.side=hn,b.needsUpdate=!0,yr(b,N,X),b.side=si,b.needsUpdate=!0,yr(b,N,X),b.side=tn):yr(b,N,X)}this.compile=function(b,N,X=null){X===null&&(X=b),p=Kt.get(X),p.init(N),_.push(p),X.traverseVisible(function(k){k.isLight&&k.layers.test(N.layers)&&(p.pushLight(k),k.castShadow&&p.pushShadow(k))}),b!==X&&b.traverseVisible(function(k){k.isLight&&k.layers.test(N.layers)&&(p.pushLight(k),k.castShadow&&p.pushShadow(k))}),p.setupLights();let W=new Set;return b.traverse(function(k){if(!(k.isMesh||k.isPoints||k.isLine||k.isSprite))return;let bt=k.material;if(bt)if(Array.isArray(bt))for(let Ct=0;Ct<bt.length;Ct++){let Wt=bt[Ct];ve(Wt,X,k),W.add(Wt)}else ve(bt,X,k),W.add(bt)}),_.pop(),p=null,W},this.compileAsync=function(b,N,X=null){let W=this.compile(b,N,X);return new Promise(k=>{function bt(){if(W.forEach(function(Ct){Et.get(Ct).currentProgram.isReady()&&W.delete(Ct)}),W.size===0){k(b);return}setTimeout(bt,10)}tt.get("KHR_parallel_shader_compile")!==null?bt():setTimeout(bt,10)})};let Ze=null;function ci(b){Ze&&Ze(b)}function _r(){Qn.stop()}function as(){Qn.start()}let Qn=new vm;Qn.setAnimationLoop(ci),typeof self<"u"&&Qn.setContext(self),this.setAnimationLoop=function(b){Ze=b,it.setAnimationLoop(b),b===null?Qn.stop():Qn.start()},it.addEventListener("sessionstart",_r),it.addEventListener("sessionend",as),this.render=function(b,N){if(N!==void 0&&N.isCamera!==!0){console.error("THREE.WebGLRenderer.render: camera is not an instance of THREE.Camera.");return}if(R===!0)return;if(b.matrixWorldAutoUpdate===!0&&b.updateMatrixWorld(),N.parent===null&&N.matrixWorldAutoUpdate===!0&&N.updateMatrixWorld(),it.enabled===!0&&it.isPresenting===!0&&(it.cameraAutoUpdate===!0&&it.updateCamera(N),N=it.getCamera()),b.isScene===!0&&b.onBeforeRender(v,b,N,C),p=Kt.get(b,_.length),p.init(N),_.push(p),yt.multiplyMatrices(N.projectionMatrix,N.matrixWorldInverse),q.setFromProjectionMatrix(yt),mt=this.localClippingEnabled,at=vt.init(this.clippingPlanes,mt),g=Lt.get(b,y.length),g.init(),y.push(g),it.enabled===!0&&it.isPresenting===!0){let bt=v.xr.getDepthSensingMesh();bt!==null&&Cs(bt,N,-1/0,v.sortObjects)}Cs(b,N,0,v.sortObjects),g.finish(),v.sortObjects===!0&&g.sort(J,st),G=it.enabled===!1||it.isPresenting===!1||it.hasDepthSensing()===!1,G&&Jt.addToRenderList(g,b),this.info.render.frame++,at===!0&&vt.beginShadows();let X=p.state.shadowsArray;Ot.render(X,b,N),at===!0&&vt.endShadows(),this.info.autoReset===!0&&this.info.reset();let W=g.opaque,k=g.transmissive;if(p.setupLights(),N.isArrayCamera){let bt=N.cameras;if(k.length>0)for(let Ct=0,Wt=bt.length;Ct<Wt;Ct++){let Yt=bt[Ct];Ri(W,k,b,Yt)}G&&Jt.render(b);for(let Ct=0,Wt=bt.length;Ct<Wt;Ct++){let Yt=bt[Ct];To(g,b,Yt,Yt.viewport)}}else k.length>0&&Ri(W,k,b,N),G&&Jt.render(b),To(g,b,N);C!==null&&(I.updateMultisampleRenderTarget(C),I.updateRenderTargetMipmap(C)),b.isScene===!0&&b.onAfterRender(v,b,N),ue.resetDefaultState(),S=-1,M=null,_.pop(),_.length>0?(p=_[_.length-1],at===!0&&vt.setGlobalState(v.clippingPlanes,p.state.camera)):p=null,y.pop(),y.length>0?g=y[y.length-1]:g=null};function Cs(b,N,X,W){if(b.visible===!1)return;if(b.layers.test(N.layers)){if(b.isGroup)X=b.renderOrder;else if(b.isLOD)b.autoUpdate===!0&&b.update(N);else if(b.isLight)p.pushLight(b),b.castShadow&&p.pushShadow(b);else if(b.isSprite){if(!b.frustumCulled||q.intersectsSprite(b)){W&&St.setFromMatrixPosition(b.matrixWorld).applyMatrix4(yt);let Ct=lt.update(b),Wt=b.material;Wt.visible&&g.push(b,Ct,Wt,X,St.z,null)}}else if((b.isMesh||b.isLine||b.isPoints)&&(!b.frustumCulled||q.intersectsObject(b))){let Ct=lt.update(b),Wt=b.material;if(W&&(b.boundingSphere!==void 0?(b.boundingSphere===null&&b.computeBoundingSphere(),St.copy(b.boundingSphere.center)):(Ct.boundingSphere===null&&Ct.computeBoundingSphere(),St.copy(Ct.boundingSphere.center)),St.applyMatrix4(b.matrixWorld).applyMatrix4(yt)),Array.isArray(Wt)){let Yt=Ct.groups;for(let ie=0,oe=Yt.length;ie<oe;ie++){let qt=Yt[ie],xe=Wt[qt.materialIndex];xe&&xe.visible&&g.push(b,Ct,xe,X,St.z,qt)}}else Wt.visible&&g.push(b,Ct,Wt,X,St.z,null)}}let bt=b.children;for(let Ct=0,Wt=bt.length;Ct<Wt;Ct++)Cs(bt[Ct],N,X,W)}function To(b,N,X,W){let k=b.opaque,bt=b.transmissive,Ct=b.transparent;p.setupLightsView(X),at===!0&&vt.setGlobalState(v.clippingPlanes,X),W&&rt.viewport(D.copy(W)),k.length>0&&Ps(k,N,X),bt.length>0&&Ps(bt,N,X),Ct.length>0&&Ps(Ct,N,X),rt.buffers.depth.setTest(!0),rt.buffers.depth.setMask(!0),rt.buffers.color.setMask(!0),rt.setPolygonOffset(!1)}function Ri(b,N,X,W){if((X.isScene===!0?X.overrideMaterial:null)!==null)return;p.state.transmissionRenderTarget[W.id]===void 0&&(p.state.transmissionRenderTarget[W.id]=new Ue(1,1,{generateMipmaps:!0,type:tt.has("EXT_color_buffer_half_float")||tt.has("EXT_color_buffer_float")?fn:Zn,minFilter:fi,samples:4,stencilBuffer:r,resolveDepthBuffer:!1,resolveStencilBuffer:!1,colorSpace:fe.workingColorSpace}));let bt=p.state.transmissionRenderTarget[W.id],Ct=W.viewport||D;bt.setSize(Ct.z,Ct.w);let Wt=v.getRenderTarget();v.setRenderTarget(bt),v.getClearColor(K),$=v.getClearAlpha(),$<1&&v.setClearColor(16777215,.5),v.clear(),G&&Jt.render(X);let Yt=v.toneMapping;v.toneMapping=ki;let ie=W.viewport;if(W.viewport!==void 0&&(W.viewport=void 0),p.setupLightsView(W),at===!0&&vt.setGlobalState(v.clippingPlanes,W),Ps(b,X,W),I.updateMultisampleRenderTarget(bt),I.updateRenderTargetMipmap(bt),tt.has("WEBGL_multisampled_render_to_texture")===!1){let oe=!1;for(let qt=0,xe=N.length;qt<xe;qt++){let Ce=N[qt],De=Ce.object,Rn=Ce.geometry,Me=Ce.material,Zt=Ce.group;if(Me.side===tn&&De.layers.test(W.layers)){let Ci=Me.side;Me.side=hn,Me.needsUpdate=!0,wo(De,X,W,Rn,Me,Zt),Me.side=Ci,Me.needsUpdate=!0,oe=!0}}oe===!0&&(I.updateMultisampleRenderTarget(bt),I.updateRenderTargetMipmap(bt))}v.setRenderTarget(Wt),v.setClearColor(K,$),ie!==void 0&&(W.viewport=ie),v.toneMapping=Yt}function Ps(b,N,X){let W=N.isScene===!0?N.overrideMaterial:null;for(let k=0,bt=b.length;k<bt;k++){let Ct=b[k],Wt=Ct.object,Yt=Ct.geometry,ie=W===null?Ct.material:W,oe=Ct.group;Wt.layers.test(X.layers)&&wo(Wt,N,X,Yt,ie,oe)}}function wo(b,N,X,W,k,bt){b.onBeforeRender(v,N,X,W,k,bt),b.modelViewMatrix.multiplyMatrices(X.matrixWorldInverse,b.matrixWorld),b.normalMatrix.getNormalMatrix(b.modelViewMatrix),k.onBeforeRender(v,N,X,W,b,bt),k.transparent===!0&&k.side===tn&&k.forceSinglePass===!1?(k.side=hn,k.needsUpdate=!0,v.renderBufferDirect(X,N,W,k,b,bt),k.side=si,k.needsUpdate=!0,v.renderBufferDirect(X,N,W,k,b,bt),k.side=tn):v.renderBufferDirect(X,N,W,k,b,bt),b.onAfterRender(v,N,X,W,k,bt)}function yr(b,N,X){N.isScene!==!0&&(N=ft);let W=Et.get(b),k=p.state.lights,bt=p.state.shadowsArray,Ct=k.state.version,Wt=Nt.getParameters(b,k.state,bt,N,X),Yt=Nt.getProgramCacheKey(Wt),ie=W.programs;W.environment=b.isMeshStandardMaterial?N.environment:null,W.fog=N.fog,W.envMap=(b.isMeshStandardMaterial?Z:T).get(b.envMap||W.environment),W.envMapRotation=W.environment!==null&&b.envMap===null?N.environmentRotation:b.envMapRotation,ie===void 0&&(b.addEventListener("dispose",ne),ie=new Map,W.programs=ie);let oe=ie.get(Yt);if(oe!==void 0){if(W.currentProgram===oe&&W.lightsStateVersion===Ct)return Ka(b,Wt),oe}else Wt.uniforms=Nt.getUniforms(b),b.onBeforeCompile(Wt,v),oe=Nt.acquireProgram(Wt,Yt),ie.set(Yt,oe),W.uniforms=Wt.uniforms;let qt=W.uniforms;return(!b.isShaderMaterial&&!b.isRawShaderMaterial||b.clipping===!0)&&(qt.clippingPlanes=vt.uniform),Ka(b,Wt),W.needsLights=Tt(b),W.lightsStateVersion=Ct,W.needsLights&&(qt.ambientLightColor.value=k.state.ambient,qt.lightProbe.value=k.state.probe,qt.directionalLights.value=k.state.directional,qt.directionalLightShadows.value=k.state.directionalShadow,qt.spotLights.value=k.state.spot,qt.spotLightShadows.value=k.state.spotShadow,qt.rectAreaLights.value=k.state.rectArea,qt.ltc_1.value=k.state.rectAreaLTC1,qt.ltc_2.value=k.state.rectAreaLTC2,qt.pointLights.value=k.state.point,qt.pointLightShadows.value=k.state.pointShadow,qt.hemisphereLights.value=k.state.hemi,qt.directionalShadowMap.value=k.state.directionalShadowMap,qt.directionalShadowMatrix.value=k.state.directionalShadowMatrix,qt.spotShadowMap.value=k.state.spotShadowMap,qt.spotLightMatrix.value=k.state.spotLightMatrix,qt.spotLightMap.value=k.state.spotLightMap,qt.pointShadowMap.value=k.state.pointShadowMap,qt.pointShadowMatrix.value=k.state.pointShadowMatrix),W.currentProgram=oe,W.uniformsList=null,oe}function Ja(b){if(b.uniformsList===null){let N=b.currentProgram.getUniforms();b.uniformsList=Xr.seqWithValue(N.seq,b.uniforms)}return b.uniformsList}function Ka(b,N){let X=Et.get(b);X.outputColorSpace=N.outputColorSpace,X.batching=N.batching,X.batchingColor=N.batchingColor,X.instancing=N.instancing,X.instancingColor=N.instancingColor,X.instancingMorph=N.instancingMorph,X.skinning=N.skinning,X.morphTargets=N.morphTargets,X.morphNormals=N.morphNormals,X.morphColors=N.morphColors,X.morphTargetsCount=N.morphTargetsCount,X.numClippingPlanes=N.numClippingPlanes,X.numIntersection=N.numClipIntersection,X.vertexAlphas=N.vertexAlphas,X.vertexTangents=N.vertexTangents,X.toneMapping=N.toneMapping}function jf(b,N,X,W,k){N.isScene!==!0&&(N=ft),I.resetTextureUnits();let bt=N.fog,Ct=W.isMeshStandardMaterial?N.environment:null,Wt=C===null?v.outputColorSpace:C.isXRRenderTarget===!0?C.texture.colorSpace:Qi,Yt=(W.isMeshStandardMaterial?Z:T).get(W.envMap||Ct),ie=W.vertexColors===!0&&!!X.attributes.color&&X.attributes.color.itemSize===4,oe=!!X.attributes.tangent&&(!!W.normalMap||W.anisotropy>0),qt=!!X.morphAttributes.position,xe=!!X.morphAttributes.normal,Ce=!!X.morphAttributes.color,De=ki;W.toneMapped&&(C===null||C.isXRRenderTarget===!0)&&(De=v.toneMapping);let Rn=X.morphAttributes.position||X.morphAttributes.normal||X.morphAttributes.color,Me=Rn!==void 0?Rn.length:0,Zt=Et.get(W),Ci=p.state.lights;if(at===!0&&(mt===!0||b!==M)){let Wn=b===M&&W.id===S;vt.setState(W,b,Wn)}let be=!1;W.version===Zt.__version?(Zt.needsLights&&Zt.lightsStateVersion!==Ci.state.version||Zt.outputColorSpace!==Wt||k.isBatchedMesh&&Zt.batching===!1||!k.isBatchedMesh&&Zt.batching===!0||k.isBatchedMesh&&Zt.batchingColor===!0&&k.colorTexture===null||k.isBatchedMesh&&Zt.batchingColor===!1&&k.colorTexture!==null||k.isInstancedMesh&&Zt.instancing===!1||!k.isInstancedMesh&&Zt.instancing===!0||k.isSkinnedMesh&&Zt.skinning===!1||!k.isSkinnedMesh&&Zt.skinning===!0||k.isInstancedMesh&&Zt.instancingColor===!0&&k.instanceColor===null||k.isInstancedMesh&&Zt.instancingColor===!1&&k.instanceColor!==null||k.isInstancedMesh&&Zt.instancingMorph===!0&&k.morphTexture===null||k.isInstancedMesh&&Zt.instancingMorph===!1&&k.morphTexture!==null||Zt.envMap!==Yt||W.fog===!0&&Zt.fog!==bt||Zt.numClippingPlanes!==void 0&&(Zt.numClippingPlanes!==vt.numPlanes||Zt.numIntersection!==vt.numIntersection)||Zt.vertexAlphas!==ie||Zt.vertexTangents!==oe||Zt.morphTargets!==qt||Zt.morphNormals!==xe||Zt.morphColors!==Ce||Zt.toneMapping!==De||Zt.morphTargetsCount!==Me)&&(be=!0):(be=!0,Zt.__version=W.version);let $n=Zt.currentProgram;be===!0&&($n=yr(W,N,k));let Mr=!1,On=!1,Ao=!1,Le=$n.getUniforms(),hi=Zt.uniforms;if(rt.useProgram($n.program)&&(Mr=!0,On=!0,Ao=!0),W.id!==S&&(S=W.id,On=!0),Mr||M!==b){rt.buffers.depth.getReversed()?(ct.copy(b.projectionMatrix),Wx(ct),Xx(ct),Le.setValue(P,"projectionMatrix",ct)):Le.setValue(P,"projectionMatrix",b.projectionMatrix),Le.setValue(P,"viewMatrix",b.matrixWorldInverse);let ls=Le.map.cameraPosition;ls!==void 0&&ls.setValue(P,Q.setFromMatrixPosition(b.matrixWorld)),ut.logarithmicDepthBuffer&&Le.setValue(P,"logDepthBufFC",2/(Math.log(b.far+1)/Math.LN2)),(W.isMeshPhongMaterial||W.isMeshToonMaterial||W.isMeshLambertMaterial||W.isMeshBasicMaterial||W.isMeshStandardMaterial||W.isShaderMaterial)&&Le.setValue(P,"isOrthographic",b.isOrthographicCamera===!0),M!==b&&(M=b,On=!0,Ao=!0)}if(k.isSkinnedMesh){Le.setOptional(P,k,"bindMatrix"),Le.setOptional(P,k,"bindMatrixInverse");let Wn=k.skeleton;Wn&&(Wn.boneTexture===null&&Wn.computeBoneTexture(),Le.setValue(P,"boneTexture",Wn.boneTexture,I))}k.isBatchedMesh&&(Le.setOptional(P,k,"batchingTexture"),Le.setValue(P,"batchingTexture",k._matricesTexture,I),Le.setOptional(P,k,"batchingIdTexture"),Le.setValue(P,"batchingIdTexture",k._indirectTexture,I),Le.setOptional(P,k,"batchingColorTexture"),k._colorsTexture!==null&&Le.setValue(P,"batchingColorTexture",k._colorsTexture,I));let Ro=X.morphAttributes;if((Ro.position!==void 0||Ro.normal!==void 0||Ro.color!==void 0)&&jt.update(k,X,$n),(On||Zt.receiveShadow!==k.receiveShadow)&&(Zt.receiveShadow=k.receiveShadow,Le.setValue(P,"receiveShadow",k.receiveShadow)),W.isMeshGouraudMaterial&&W.envMap!==null&&(hi.envMap.value=Yt,hi.flipEnvMap.value=Yt.isCubeTexture&&Yt.isRenderTargetTexture===!1?-1:1),W.isMeshStandardMaterial&&W.envMap===null&&N.environment!==null&&(hi.envMapIntensity.value=N.environmentIntensity),On&&(Le.setValue(P,"toneMappingExposure",v.toneMappingExposure),Zt.needsLights&&xt(hi,Ao),bt&&W.fog===!0&&Rt.refreshFogUniforms(hi,bt),Rt.refreshMaterialUniforms(hi,W,L,B,p.state.transmissionRenderTarget[b.id]),Xr.upload(P,Ja(Zt),hi,I)),W.isShaderMaterial&&W.uniformsNeedUpdate===!0&&(Xr.upload(P,Ja(Zt),hi,I),W.uniformsNeedUpdate=!1),W.isSpriteMaterial&&Le.setValue(P,"center",k.center),Le.setValue(P,"modelViewMatrix",k.modelViewMatrix),Le.setValue(P,"normalMatrix",k.normalMatrix),Le.setValue(P,"modelMatrix",k.matrixWorld),W.isShaderMaterial||W.isRawShaderMaterial){let Wn=W.uniformsGroups;for(let ls=0,cs=Wn.length;ls<cs;ls++){let Qf=Wn[ls];H.update(Qf,$n),H.bind(Qf,$n)}}return $n}function xt(b,N){b.ambientLightColor.needsUpdate=N,b.lightProbe.needsUpdate=N,b.directionalLights.needsUpdate=N,b.directionalLightShadows.needsUpdate=N,b.pointLights.needsUpdate=N,b.pointLightShadows.needsUpdate=N,b.spotLights.needsUpdate=N,b.spotLightShadows.needsUpdate=N,b.rectAreaLights.needsUpdate=N,b.hemisphereLights.needsUpdate=N}function Tt(b){return b.isMeshLambertMaterial||b.isMeshToonMaterial||b.isMeshPhongMaterial||b.isMeshStandardMaterial||b.isShadowMaterial||b.isShaderMaterial&&b.lights===!0}this.getActiveCubeFace=function(){return E},this.getActiveMipmapLevel=function(){return A},this.getRenderTarget=function(){return C},this.setRenderTargetTextures=function(b,N,X){Et.get(b.texture).__webglTexture=N,Et.get(b.depthTexture).__webglTexture=X;let W=Et.get(b);W.__hasExternalTextures=!0,W.__autoAllocateDepthBuffer=X===void 0,W.__autoAllocateDepthBuffer||tt.has("WEBGL_multisampled_render_to_texture")===!0&&(console.warn("THREE.WebGLRenderer: Render-to-texture extension was disabled because an external texture was provided"),W.__useRenderToTexture=!1)},this.setRenderTargetFramebuffer=function(b,N){let X=Et.get(b);X.__webglFramebuffer=N,X.__useDefaultFramebuffer=N===void 0},this.setRenderTarget=function(b,N=0,X=0){C=b,E=N,A=X;let W=!0,k=null,bt=!1,Ct=!1;if(b){let Yt=Et.get(b);if(Yt.__useDefaultFramebuffer!==void 0)rt.bindFramebuffer(P.FRAMEBUFFER,null),W=!1;else if(Yt.__webglFramebuffer===void 0)I.setupRenderTarget(b);else if(Yt.__hasExternalTextures)I.rebindTextures(b,Et.get(b.texture).__webglTexture,Et.get(b.depthTexture).__webglTexture);else if(b.depthBuffer){let qt=b.depthTexture;if(Yt.__boundDepthTexture!==qt){if(qt!==null&&Et.has(qt)&&(b.width!==qt.image.width||b.height!==qt.image.height))throw new Error("WebGLRenderTarget: Attached DepthTexture is initialized to the incorrect size.");I.setupDepthRenderbuffer(b)}}let ie=b.texture;(ie.isData3DTexture||ie.isDataArrayTexture||ie.isCompressedArrayTexture)&&(Ct=!0);let oe=Et.get(b).__webglFramebuffer;b.isWebGLCubeRenderTarget?(Array.isArray(oe[N])?k=oe[N][X]:k=oe[N],bt=!0):b.samples>0&&I.useMultisampledRTT(b)===!1?k=Et.get(b).__webglMultisampledFramebuffer:Array.isArray(oe)?k=oe[X]:k=oe,D.copy(b.viewport),V.copy(b.scissor),F=b.scissorTest}else D.copy(j).multiplyScalar(L).floor(),V.copy(dt).multiplyScalar(L).floor(),F=_t;if(rt.bindFramebuffer(P.FRAMEBUFFER,k)&&W&&rt.drawBuffers(b,k),rt.viewport(D),rt.scissor(V),rt.setScissorTest(F),bt){let Yt=Et.get(b.texture);P.framebufferTexture2D(P.FRAMEBUFFER,P.COLOR_ATTACHMENT0,P.TEXTURE_CUBE_MAP_POSITIVE_X+N,Yt.__webglTexture,X)}else if(Ct){let Yt=Et.get(b.texture),ie=N||0;P.framebufferTextureLayer(P.FRAMEBUFFER,P.COLOR_ATTACHMENT0,Yt.__webglTexture,X||0,ie)}S=-1},this.readRenderTargetPixels=function(b,N,X,W,k,bt,Ct){if(!(b&&b.isWebGLRenderTarget)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");return}let Wt=Et.get(b).__webglFramebuffer;if(b.isWebGLCubeRenderTarget&&Ct!==void 0&&(Wt=Wt[Ct]),Wt){rt.bindFramebuffer(P.FRAMEBUFFER,Wt);try{let Yt=b.texture,ie=Yt.format,oe=Yt.type;if(!ut.textureFormatReadable(ie)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in RGBA or implementation defined format.");return}if(!ut.textureTypeReadable(oe)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in UnsignedByteType or implementation defined type.");return}N>=0&&N<=b.width-W&&X>=0&&X<=b.height-k&&P.readPixels(N,X,W,k,Qt.convert(ie),Qt.convert(oe),bt)}finally{let Yt=C!==null?Et.get(C).__webglFramebuffer:null;rt.bindFramebuffer(P.FRAMEBUFFER,Yt)}}},this.readRenderTargetPixelsAsync=async function(b,N,X,W,k,bt,Ct){if(!(b&&b.isWebGLRenderTarget))throw new Error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");let Wt=Et.get(b).__webglFramebuffer;if(b.isWebGLCubeRenderTarget&&Ct!==void 0&&(Wt=Wt[Ct]),Wt){let Yt=b.texture,ie=Yt.format,oe=Yt.type;if(!ut.textureFormatReadable(ie))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in RGBA or implementation defined format.");if(!ut.textureTypeReadable(oe))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in UnsignedByteType or implementation defined type.");if(N>=0&&N<=b.width-W&&X>=0&&X<=b.height-k){rt.bindFramebuffer(P.FRAMEBUFFER,Wt);let qt=P.createBuffer();P.bindBuffer(P.PIXEL_PACK_BUFFER,qt),P.bufferData(P.PIXEL_PACK_BUFFER,bt.byteLength,P.STREAM_READ),P.readPixels(N,X,W,k,Qt.convert(ie),Qt.convert(oe),0);let xe=C!==null?Et.get(C).__webglFramebuffer:null;rt.bindFramebuffer(P.FRAMEBUFFER,xe);let Ce=P.fenceSync(P.SYNC_GPU_COMMANDS_COMPLETE,0);return P.flush(),await Gx(P,Ce,4),P.bindBuffer(P.PIXEL_PACK_BUFFER,qt),P.getBufferSubData(P.PIXEL_PACK_BUFFER,0,bt),P.deleteBuffer(qt),P.deleteSync(Ce),bt}else throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: requested read bounds are out of range.")}},this.copyFramebufferToTexture=function(b,N=null,X=0){b.isTexture!==!0&&(Ho("WebGLRenderer: copyFramebufferToTexture function signature has changed."),N=arguments[0]||null,b=arguments[1]);let W=Math.pow(2,-X),k=Math.floor(b.image.width*W),bt=Math.floor(b.image.height*W),Ct=N!==null?N.x:0,Wt=N!==null?N.y:0;I.setTexture2D(b,0),P.copyTexSubImage2D(P.TEXTURE_2D,X,0,0,Ct,Wt,k,bt),rt.unbindTexture()},this.copyTextureToTexture=function(b,N,X=null,W=null,k=0){b.isTexture!==!0&&(Ho("WebGLRenderer: copyTextureToTexture function signature has changed."),W=arguments[0]||null,b=arguments[1],N=arguments[2],k=arguments[3]||0,X=null);let bt,Ct,Wt,Yt,ie,oe,qt,xe,Ce,De=b.isCompressedTexture?b.mipmaps[k]:b.image;X!==null?(bt=X.max.x-X.min.x,Ct=X.max.y-X.min.y,Wt=X.isBox3?X.max.z-X.min.z:1,Yt=X.min.x,ie=X.min.y,oe=X.isBox3?X.min.z:0):(bt=De.width,Ct=De.height,Wt=De.depth||1,Yt=0,ie=0,oe=0),W!==null?(qt=W.x,xe=W.y,Ce=W.z):(qt=0,xe=0,Ce=0);let Rn=Qt.convert(N.format),Me=Qt.convert(N.type),Zt;N.isData3DTexture?(I.setTexture3D(N,0),Zt=P.TEXTURE_3D):N.isDataArrayTexture||N.isCompressedArrayTexture?(I.setTexture2DArray(N,0),Zt=P.TEXTURE_2D_ARRAY):(I.setTexture2D(N,0),Zt=P.TEXTURE_2D),P.pixelStorei(P.UNPACK_FLIP_Y_WEBGL,N.flipY),P.pixelStorei(P.UNPACK_PREMULTIPLY_ALPHA_WEBGL,N.premultiplyAlpha),P.pixelStorei(P.UNPACK_ALIGNMENT,N.unpackAlignment);let Ci=P.getParameter(P.UNPACK_ROW_LENGTH),be=P.getParameter(P.UNPACK_IMAGE_HEIGHT),$n=P.getParameter(P.UNPACK_SKIP_PIXELS),Mr=P.getParameter(P.UNPACK_SKIP_ROWS),On=P.getParameter(P.UNPACK_SKIP_IMAGES);P.pixelStorei(P.UNPACK_ROW_LENGTH,De.width),P.pixelStorei(P.UNPACK_IMAGE_HEIGHT,De.height),P.pixelStorei(P.UNPACK_SKIP_PIXELS,Yt),P.pixelStorei(P.UNPACK_SKIP_ROWS,ie),P.pixelStorei(P.UNPACK_SKIP_IMAGES,oe);let Ao=b.isDataArrayTexture||b.isData3DTexture,Le=N.isDataArrayTexture||N.isData3DTexture;if(b.isRenderTargetTexture||b.isDepthTexture){let hi=Et.get(b),Ro=Et.get(N),Wn=Et.get(hi.__renderTarget),ls=Et.get(Ro.__renderTarget);rt.bindFramebuffer(P.READ_FRAMEBUFFER,Wn.__webglFramebuffer),rt.bindFramebuffer(P.DRAW_FRAMEBUFFER,ls.__webglFramebuffer);for(let cs=0;cs<Wt;cs++)Ao&&P.framebufferTextureLayer(P.READ_FRAMEBUFFER,P.COLOR_ATTACHMENT0,Et.get(b).__webglTexture,k,oe+cs),b.isDepthTexture?(Le&&P.framebufferTextureLayer(P.DRAW_FRAMEBUFFER,P.COLOR_ATTACHMENT0,Et.get(N).__webglTexture,k,Ce+cs),P.blitFramebuffer(Yt,ie,bt,Ct,qt,xe,bt,Ct,P.DEPTH_BUFFER_BIT,P.NEAREST)):Le?P.copyTexSubImage3D(Zt,k,qt,xe,Ce+cs,Yt,ie,bt,Ct):P.copyTexSubImage2D(Zt,k,qt,xe,Ce+cs,Yt,ie,bt,Ct);rt.bindFramebuffer(P.READ_FRAMEBUFFER,null),rt.bindFramebuffer(P.DRAW_FRAMEBUFFER,null)}else Le?b.isDataTexture||b.isData3DTexture?P.texSubImage3D(Zt,k,qt,xe,Ce,bt,Ct,Wt,Rn,Me,De.data):N.isCompressedArrayTexture?P.compressedTexSubImage3D(Zt,k,qt,xe,Ce,bt,Ct,Wt,Rn,De.data):P.texSubImage3D(Zt,k,qt,xe,Ce,bt,Ct,Wt,Rn,Me,De):b.isDataTexture?P.texSubImage2D(P.TEXTURE_2D,k,qt,xe,bt,Ct,Rn,Me,De.data):b.isCompressedTexture?P.compressedTexSubImage2D(P.TEXTURE_2D,k,qt,xe,De.width,De.height,Rn,De.data):P.texSubImage2D(P.TEXTURE_2D,k,qt,xe,bt,Ct,Rn,Me,De);P.pixelStorei(P.UNPACK_ROW_LENGTH,Ci),P.pixelStorei(P.UNPACK_IMAGE_HEIGHT,be),P.pixelStorei(P.UNPACK_SKIP_PIXELS,$n),P.pixelStorei(P.UNPACK_SKIP_ROWS,Mr),P.pixelStorei(P.UNPACK_SKIP_IMAGES,On),k===0&&N.generateMipmaps&&P.generateMipmap(Zt),rt.unbindTexture()},this.copyTextureToTexture3D=function(b,N,X=null,W=null,k=0){return b.isTexture!==!0&&(Ho("WebGLRenderer: copyTextureToTexture3D function signature has changed."),X=arguments[0]||null,W=arguments[1]||null,b=arguments[2],N=arguments[3],k=arguments[4]||0),Ho('WebGLRenderer: copyTextureToTexture3D function has been deprecated. Use "copyTextureToTexture" instead.'),this.copyTextureToTexture(b,N,X,W,k)},this.initRenderTarget=function(b){Et.get(b).__webglFramebuffer===void 0&&I.setupRenderTarget(b)},this.initTexture=function(b){b.isCubeTexture?I.setTextureCube(b,0):b.isData3DTexture?I.setTexture3D(b,0):b.isDataArrayTexture||b.isCompressedArrayTexture?I.setTexture2DArray(b,0):I.setTexture2D(b,0),rt.unbindTexture()},this.resetState=function(){E=0,A=0,C=null,rt.reset(),ue.reset()},typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}get coordinateSystem(){return pi}get outputColorSpace(){return this._outputColorSpace}set outputColorSpace(t){this._outputColorSpace=t;let e=this.getContext();e.drawingBufferColorspace=fe._getDrawingBufferColorSpace(t),e.unpackColorSpace=fe._getUnpackColorSpace()}},Cc=class s{constructor(t,e=25e-5){this.isFogExp2=!0,this.name="",this.color=new Mt(t),this.density=e}clone(){return new s(this.color,this.density)}toJSON(){return{type:"FogExp2",name:this.name,color:this.color.getHex(),density:this.density}}},Pc=class s{constructor(t,e=1,n=1e3){this.isFog=!0,this.name="",this.color=new Mt(t),this.near=e,this.far=n}clone(){return new s(this.color,this.near,this.far)}toJSON(){return{type:"Fog",name:this.name,color:this.color.getHex(),near:this.near,far:this.far}}},vi=class extends ye{constructor(){super(),this.isScene=!0,this.type="Scene",this.background=null,this.environment=null,this.fog=null,this.backgroundBlurriness=0,this.backgroundIntensity=1,this.backgroundRotation=new kn,this.environmentIntensity=1,this.environmentRotation=new kn,this.overrideMaterial=null,typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}copy(t,e){return super.copy(t,e),t.background!==null&&(this.background=t.background.clone()),t.environment!==null&&(this.environment=t.environment.clone()),t.fog!==null&&(this.fog=t.fog.clone()),this.backgroundBlurriness=t.backgroundBlurriness,this.backgroundIntensity=t.backgroundIntensity,this.backgroundRotation.copy(t.backgroundRotation),this.environmentIntensity=t.environmentIntensity,this.environmentRotation.copy(t.environmentRotation),t.overrideMaterial!==null&&(this.overrideMaterial=t.overrideMaterial.clone()),this.matrixAutoUpdate=t.matrixAutoUpdate,this}toJSON(t){let e=super.toJSON(t);return this.fog!==null&&(e.object.fog=this.fog.toJSON()),this.backgroundBlurriness>0&&(e.object.backgroundBlurriness=this.backgroundBlurriness),this.backgroundIntensity!==1&&(e.object.backgroundIntensity=this.backgroundIntensity),e.object.backgroundRotation=this.backgroundRotation.toArray(),this.environmentIntensity!==1&&(e.object.environmentIntensity=this.environmentIntensity),e.object.environmentRotation=this.environmentRotation.toArray(),e}},sr=class{constructor(t,e){this.isInterleavedBuffer=!0,this.array=t,this.stride=e,this.count=t!==void 0?t.length/e:0,this.usage=oa,this.updateRanges=[],this.version=0,this.uuid=zn()}onUploadCallback(){}set needsUpdate(t){t===!0&&this.version++}setUsage(t){return this.usage=t,this}addUpdateRange(t,e){this.updateRanges.push({start:t,count:e})}clearUpdateRanges(){this.updateRanges.length=0}copy(t){return this.array=new t.array.constructor(t.array),this.count=t.count,this.stride=t.stride,this.usage=t.usage,this}copyAt(t,e,n){t*=this.stride,n*=e.stride;for(let i=0,r=this.stride;i<r;i++)this.array[t+i]=e.array[n+i];return this}set(t,e=0){return this.array.set(t,e),this}clone(t){t.arrayBuffers===void 0&&(t.arrayBuffers={}),this.array.buffer._uuid===void 0&&(this.array.buffer._uuid=zn()),t.arrayBuffers[this.array.buffer._uuid]===void 0&&(t.arrayBuffers[this.array.buffer._uuid]=this.array.slice(0).buffer);let e=new this.array.constructor(t.arrayBuffers[this.array.buffer._uuid]),n=new this.constructor(e,this.stride);return n.setUsage(this.usage),n}onUpload(t){return this.onUploadCallback=t,this}toJSON(t){return t.arrayBuffers===void 0&&(t.arrayBuffers={}),this.array.buffer._uuid===void 0&&(this.array.buffer._uuid=zn()),t.arrayBuffers[this.array.buffer._uuid]===void 0&&(t.arrayBuffers[this.array.buffer._uuid]=Array.from(new Uint32Array(this.array.buffer))),{uuid:this.uuid,buffer:this.array.buffer._uuid,type:this.array.constructor.name,stride:this.stride}}},yn=new w,vs=class s{constructor(t,e,n,i=!1){this.isInterleavedBufferAttribute=!0,this.name="",this.data=t,this.itemSize=e,this.offset=n,this.normalized=i}get count(){return this.data.count}get array(){return this.data.array}set needsUpdate(t){this.data.needsUpdate=t}applyMatrix4(t){for(let e=0,n=this.data.count;e<n;e++)yn.fromBufferAttribute(this,e),yn.applyMatrix4(t),this.setXYZ(e,yn.x,yn.y,yn.z);return this}applyNormalMatrix(t){for(let e=0,n=this.count;e<n;e++)yn.fromBufferAttribute(this,e),yn.applyNormalMatrix(t),this.setXYZ(e,yn.x,yn.y,yn.z);return this}transformDirection(t){for(let e=0,n=this.count;e<n;e++)yn.fromBufferAttribute(this,e),yn.transformDirection(t),this.setXYZ(e,yn.x,yn.y,yn.z);return this}getComponent(t,e){let n=this.array[t*this.data.stride+this.offset+e];return this.normalized&&(n=bn(n,this.array)),n}setComponent(t,e,n){return this.normalized&&(n=re(n,this.array)),this.data.array[t*this.data.stride+this.offset+e]=n,this}setX(t,e){return this.normalized&&(e=re(e,this.array)),this.data.array[t*this.data.stride+this.offset]=e,this}setY(t,e){return this.normalized&&(e=re(e,this.array)),this.data.array[t*this.data.stride+this.offset+1]=e,this}setZ(t,e){return this.normalized&&(e=re(e,this.array)),this.data.array[t*this.data.stride+this.offset+2]=e,this}setW(t,e){return this.normalized&&(e=re(e,this.array)),this.data.array[t*this.data.stride+this.offset+3]=e,this}getX(t){let e=this.data.array[t*this.data.stride+this.offset];return this.normalized&&(e=bn(e,this.array)),e}getY(t){let e=this.data.array[t*this.data.stride+this.offset+1];return this.normalized&&(e=bn(e,this.array)),e}getZ(t){let e=this.data.array[t*this.data.stride+this.offset+2];return this.normalized&&(e=bn(e,this.array)),e}getW(t){let e=this.data.array[t*this.data.stride+this.offset+3];return this.normalized&&(e=bn(e,this.array)),e}setXY(t,e,n){return t=t*this.data.stride+this.offset,this.normalized&&(e=re(e,this.array),n=re(n,this.array)),this.data.array[t+0]=e,this.data.array[t+1]=n,this}setXYZ(t,e,n,i){return t=t*this.data.stride+this.offset,this.normalized&&(e=re(e,this.array),n=re(n,this.array),i=re(i,this.array)),this.data.array[t+0]=e,this.data.array[t+1]=n,this.data.array[t+2]=i,this}setXYZW(t,e,n,i,r){return t=t*this.data.stride+this.offset,this.normalized&&(e=re(e,this.array),n=re(n,this.array),i=re(i,this.array),r=re(r,this.array)),this.data.array[t+0]=e,this.data.array[t+1]=n,this.data.array[t+2]=i,this.data.array[t+3]=r,this}clone(t){if(t===void 0){console.log("THREE.InterleavedBufferAttribute.clone(): Cloning an interleaved buffer attribute will de-interleave buffer data.");let e=[];for(let n=0;n<this.count;n++){let i=n*this.data.stride+this.offset;for(let r=0;r<this.itemSize;r++)e.push(this.data.array[i+r])}return new pe(new this.array.constructor(e),this.itemSize,this.normalized)}else return t.interleavedBuffers===void 0&&(t.interleavedBuffers={}),t.interleavedBuffers[this.data.uuid]===void 0&&(t.interleavedBuffers[this.data.uuid]=this.data.clone(t)),new s(t.interleavedBuffers[this.data.uuid],this.itemSize,this.offset,this.normalized)}toJSON(t){if(t===void 0){console.log("THREE.InterleavedBufferAttribute.toJSON(): Serializing an interleaved buffer attribute will de-interleave buffer data.");let e=[];for(let n=0;n<this.count;n++){let i=n*this.data.stride+this.offset;for(let r=0;r<this.itemSize;r++)e.push(this.data.array[i+r])}return{itemSize:this.itemSize,type:this.array.constructor.name,array:e,normalized:this.normalized}}else return t.interleavedBuffers===void 0&&(t.interleavedBuffers={}),t.interleavedBuffers[this.data.uuid]===void 0&&(t.interleavedBuffers[this.data.uuid]=this.data.toJSON(t)),{isInterleavedBufferAttribute:!0,itemSize:this.itemSize,data:this.data.uuid,offset:this.offset,normalized:this.normalized}}},ma=class extends ln{static get type(){return"SpriteMaterial"}constructor(t){super(),this.isSpriteMaterial=!0,this.color=new Mt(16777215),this.map=null,this.alphaMap=null,this.rotation=0,this.sizeAttenuation=!0,this.transparent=!0,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.alphaMap=t.alphaMap,this.rotation=t.rotation,this.sizeAttenuation=t.sizeAttenuation,this.fog=t.fog,this}},Nr,Lo=new w,Or=new w,Fr=new w,Br=new nt,Uo=new nt,Em=new Xt,xl=new w,No=new w,vl=new w,Gp=new nt,wu=new nt,Wp=new nt,Ic=class extends ye{constructor(t=new ma){if(super(),this.isSprite=!0,this.type="Sprite",Nr===void 0){Nr=new $t;let e=new Float32Array([-.5,-.5,0,0,0,.5,-.5,0,1,0,.5,.5,0,1,1,-.5,.5,0,0,1]),n=new sr(e,5);Nr.setIndex([0,1,2,0,2,3]),Nr.setAttribute("position",new vs(n,3,0,!1)),Nr.setAttribute("uv",new vs(n,2,3,!1))}this.geometry=Nr,this.material=t,this.center=new nt(.5,.5)}raycast(t,e){t.camera===null&&console.error('THREE.Sprite: "Raycaster.camera" needs to be set in order to raycast against sprites.'),Or.setFromMatrixScale(this.matrixWorld),Em.copy(t.camera.matrixWorld),this.modelViewMatrix.multiplyMatrices(t.camera.matrixWorldInverse,this.matrixWorld),Fr.setFromMatrixPosition(this.modelViewMatrix),t.camera.isPerspectiveCamera&&this.material.sizeAttenuation===!1&&Or.multiplyScalar(-Fr.z);let n=this.material.rotation,i,r;n!==0&&(r=Math.cos(n),i=Math.sin(n));let o=this.center;_l(xl.set(-.5,-.5,0),Fr,o,Or,i,r),_l(No.set(.5,-.5,0),Fr,o,Or,i,r),_l(vl.set(.5,.5,0),Fr,o,Or,i,r),Gp.set(0,0),wu.set(1,0),Wp.set(1,1);let a=t.ray.intersectTriangle(xl,No,vl,!1,Lo);if(a===null&&(_l(No.set(-.5,.5,0),Fr,o,Or,i,r),wu.set(0,1),a=t.ray.intersectTriangle(xl,vl,No,!1,Lo),a===null))return;let l=t.ray.origin.distanceTo(Lo);l<t.near||l>t.far||e.push({distance:l,point:Lo.clone(),uv:di.getInterpolation(Lo,xl,No,vl,Gp,wu,Wp,new nt),face:null,object:this})}copy(t,e){return super.copy(t,e),t.center!==void 0&&this.center.copy(t.center),this.material=t.material,this}};function _l(s,t,e,n,i,r){Br.subVectors(s,e).addScalar(.5).multiply(n),i!==void 0?(Uo.x=r*Br.x-i*Br.y,Uo.y=i*Br.x+r*Br.y):Uo.copy(Br),s.copy(t),s.x+=Uo.x,s.y+=Uo.y,s.applyMatrix4(Em)}var yl=new w,Xp=new w,Dc=class extends ye{constructor(){super(),this._currentLevel=0,this.type="LOD",Object.defineProperties(this,{levels:{enumerable:!0,value:[]},isLOD:{value:!0}}),this.autoUpdate=!0}copy(t){super.copy(t,!1);let e=t.levels;for(let n=0,i=e.length;n<i;n++){let r=e[n];this.addLevel(r.object.clone(),r.distance,r.hysteresis)}return this.autoUpdate=t.autoUpdate,this}addLevel(t,e=0,n=0){e=Math.abs(e);let i=this.levels,r;for(r=0;r<i.length&&!(e<i[r].distance);r++);return i.splice(r,0,{distance:e,hysteresis:n,object:t}),this.add(t),this}removeLevel(t){let e=this.levels;for(let n=0;n<e.length;n++)if(e[n].distance===t){let i=e.splice(n,1);return this.remove(i[0].object),!0}return!1}getCurrentLevel(){return this._currentLevel}getObjectForDistance(t){let e=this.levels;if(e.length>0){let n,i;for(n=1,i=e.length;n<i;n++){let r=e[n].distance;if(e[n].object.visible&&(r-=r*e[n].hysteresis),t<r)break}return e[n-1].object}return null}raycast(t,e){if(this.levels.length>0){yl.setFromMatrixPosition(this.matrixWorld);let i=t.ray.origin.distanceTo(yl);this.getObjectForDistance(i).raycast(t,e)}}update(t){let e=this.levels;if(e.length>1){yl.setFromMatrixPosition(t.matrixWorld),Xp.setFromMatrixPosition(this.matrixWorld);let n=yl.distanceTo(Xp)/t.zoom;e[0].object.visible=!0;let i,r;for(i=1,r=e.length;i<r;i++){let o=e[i].distance;if(e[i].object.visible&&(o-=o*e[i].hysteresis),n>=o)e[i-1].object.visible=!1,e[i].object.visible=!0;else break}for(this._currentLevel=i-1;i<r;i++)e[i].object.visible=!1}}toJSON(t){let e=super.toJSON(t);this.autoUpdate===!1&&(e.object.autoUpdate=!1),e.object.levels=[];let n=this.levels;for(let i=0,r=n.length;i<r;i++){let o=n[i];e.object.levels.push({object:o.object.uuid,distance:o.distance,hysteresis:o.hysteresis})}return e}},Yp=new w,qp=new me,Zp=new me,GM=new w,Jp=new Xt,Ml=new w,Au=new an,Kp=new Xt,Ru=new gi,Lc=class extends zt{constructor(t,e){super(t,e),this.isSkinnedMesh=!0,this.type="SkinnedMesh",this.bindMode=Wu,this.bindMatrix=new Xt,this.bindMatrixInverse=new Xt,this.boundingBox=null,this.boundingSphere=null}computeBoundingBox(){let t=this.geometry;this.boundingBox===null&&(this.boundingBox=new un),this.boundingBox.makeEmpty();let e=t.getAttribute("position");for(let n=0;n<e.count;n++)this.getVertexPosition(n,Ml),this.boundingBox.expandByPoint(Ml)}computeBoundingSphere(){let t=this.geometry;this.boundingSphere===null&&(this.boundingSphere=new an),this.boundingSphere.makeEmpty();let e=t.getAttribute("position");for(let n=0;n<e.count;n++)this.getVertexPosition(n,Ml),this.boundingSphere.expandByPoint(Ml)}copy(t,e){return super.copy(t,e),this.bindMode=t.bindMode,this.bindMatrix.copy(t.bindMatrix),this.bindMatrixInverse.copy(t.bindMatrixInverse),this.skeleton=t.skeleton,t.boundingBox!==null&&(this.boundingBox=t.boundingBox.clone()),t.boundingSphere!==null&&(this.boundingSphere=t.boundingSphere.clone()),this}raycast(t,e){let n=this.material,i=this.matrixWorld;n!==void 0&&(this.boundingSphere===null&&this.computeBoundingSphere(),Au.copy(this.boundingSphere),Au.applyMatrix4(i),t.ray.intersectsSphere(Au)!==!1&&(Kp.copy(i).invert(),Ru.copy(t.ray).applyMatrix4(Kp),!(this.boundingBox!==null&&Ru.intersectsBox(this.boundingBox)===!1)&&this._computeIntersections(t,e,Ru)))}getVertexPosition(t,e){return super.getVertexPosition(t,e),this.applyBoneTransform(t,e),e}bind(t,e){this.skeleton=t,e===void 0&&(this.updateMatrixWorld(!0),this.skeleton.calculateInverses(),e=this.matrixWorld),this.bindMatrix.copy(e),this.bindMatrixInverse.copy(e).invert()}pose(){this.skeleton.pose()}normalizeSkinWeights(){let t=new me,e=this.geometry.attributes.skinWeight;for(let n=0,i=e.count;n<i;n++){t.fromBufferAttribute(e,n);let r=1/t.manhattanLength();r!==1/0?t.multiplyScalar(r):t.set(1,0,0,0),e.setXYZW(n,t.x,t.y,t.z,t.w)}}updateMatrixWorld(t){super.updateMatrixWorld(t),this.bindMode===Wu?this.bindMatrixInverse.copy(this.matrixWorld).invert():this.bindMode===j0?this.bindMatrixInverse.copy(this.bindMatrix).invert():console.warn("THREE.SkinnedMesh: Unrecognized bindMode: "+this.bindMode)}applyBoneTransform(t,e){let n=this.skeleton,i=this.geometry;qp.fromBufferAttribute(i.attributes.skinIndex,t),Zp.fromBufferAttribute(i.attributes.skinWeight,t),Yp.copy(e).applyMatrix4(this.bindMatrix),e.set(0,0,0);for(let r=0;r<4;r++){let o=Zp.getComponent(r);if(o!==0){let a=qp.getComponent(r);Jp.multiplyMatrices(n.bones[a].matrixWorld,n.boneInverses[a]),e.addScaledVector(GM.copy(Yp).applyMatrix4(Jp),o)}}return e.applyMatrix4(this.bindMatrixInverse)}},ga=class extends ye{constructor(){super(),this.isBone=!0,this.type="Bone"}},vn=class extends $e{constructor(t=null,e=1,n=1,i,r,o,a,l,c=je,h=je,u,d){super(null,o,a,l,c,h,i,r,u,d),this.isDataTexture=!0,this.image={data:t,width:e,height:n},this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1}},jp=new Xt,WM=new Xt,Uc=class s{constructor(t=[],e=[]){this.uuid=zn(),this.bones=t.slice(0),this.boneInverses=e,this.boneMatrices=null,this.boneTexture=null,this.init()}init(){let t=this.bones,e=this.boneInverses;if(this.boneMatrices=new Float32Array(t.length*16),e.length===0)this.calculateInverses();else if(t.length!==e.length){console.warn("THREE.Skeleton: Number of inverse bone matrices does not match amount of bones."),this.boneInverses=[];for(let n=0,i=this.bones.length;n<i;n++)this.boneInverses.push(new Xt)}}calculateInverses(){this.boneInverses.length=0;for(let t=0,e=this.bones.length;t<e;t++){let n=new Xt;this.bones[t]&&n.copy(this.bones[t].matrixWorld).invert(),this.boneInverses.push(n)}}pose(){for(let t=0,e=this.bones.length;t<e;t++){let n=this.bones[t];n&&n.matrixWorld.copy(this.boneInverses[t]).invert()}for(let t=0,e=this.bones.length;t<e;t++){let n=this.bones[t];n&&(n.parent&&n.parent.isBone?(n.matrix.copy(n.parent.matrixWorld).invert(),n.matrix.multiply(n.matrixWorld)):n.matrix.copy(n.matrixWorld),n.matrix.decompose(n.position,n.quaternion,n.scale))}}update(){let t=this.bones,e=this.boneInverses,n=this.boneMatrices,i=this.boneTexture;for(let r=0,o=t.length;r<o;r++){let a=t[r]?t[r].matrixWorld:WM;jp.multiplyMatrices(a,e[r]),jp.toArray(n,r*16)}i!==null&&(i.needsUpdate=!0)}clone(){return new s(this.bones,this.boneInverses)}computeBoneTexture(){let t=Math.sqrt(this.bones.length*4);t=Math.ceil(t/4)*4,t=Math.max(t,4);let e=new Float32Array(t*t*4);e.set(this.boneMatrices);let n=new vn(e,t,t,cn,In);return n.needsUpdate=!0,this.boneMatrices=e,this.boneTexture=n,this}getBoneByName(t){for(let e=0,n=this.bones.length;e<n;e++){let i=this.bones[e];if(i.name===t)return i}}dispose(){this.boneTexture!==null&&(this.boneTexture.dispose(),this.boneTexture=null)}fromJSON(t,e){this.uuid=t.uuid;for(let n=0,i=t.bones.length;n<i;n++){let r=t.bones[n],o=e[r];o===void 0&&(console.warn("THREE.Skeleton: No bone found with UUID:",r),o=new ga),this.bones.push(o),this.boneInverses.push(new Xt().fromArray(t.boneInverses[n]))}return this.init(),this}toJSON(){let t={metadata:{version:4.6,type:"Skeleton",generator:"Skeleton.toJSON"},bones:[],boneInverses:[]};t.uuid=this.uuid;let e=this.bones,n=this.boneInverses;for(let i=0,r=e.length;i<r;i++){let o=e[i];t.bones.push(o.uuid);let a=n[i];t.boneInverses.push(a.toArray())}return t}},Yi=class extends pe{constructor(t,e,n,i=1){super(t,e,n),this.isInstancedBufferAttribute=!0,this.meshPerAttribute=i}copy(t){return super.copy(t),this.meshPerAttribute=t.meshPerAttribute,this}toJSON(){let t=super.toJSON();return t.meshPerAttribute=this.meshPerAttribute,t.isInstancedBufferAttribute=!0,t}},zr=new Xt,Qp=new Xt,bl=[],$p=new un,XM=new Xt,Oo=new zt,Fo=new an,Nc=class extends zt{constructor(t,e,n){super(t,e),this.isInstancedMesh=!0,this.instanceMatrix=new Yi(new Float32Array(n*16),16),this.instanceColor=null,this.morphTexture=null,this.count=n,this.boundingBox=null,this.boundingSphere=null;for(let i=0;i<n;i++)this.setMatrixAt(i,XM)}computeBoundingBox(){let t=this.geometry,e=this.count;this.boundingBox===null&&(this.boundingBox=new un),t.boundingBox===null&&t.computeBoundingBox(),this.boundingBox.makeEmpty();for(let n=0;n<e;n++)this.getMatrixAt(n,zr),$p.copy(t.boundingBox).applyMatrix4(zr),this.boundingBox.union($p)}computeBoundingSphere(){let t=this.geometry,e=this.count;this.boundingSphere===null&&(this.boundingSphere=new an),t.boundingSphere===null&&t.computeBoundingSphere(),this.boundingSphere.makeEmpty();for(let n=0;n<e;n++)this.getMatrixAt(n,zr),Fo.copy(t.boundingSphere).applyMatrix4(zr),this.boundingSphere.union(Fo)}copy(t,e){return super.copy(t,e),this.instanceMatrix.copy(t.instanceMatrix),t.morphTexture!==null&&(this.morphTexture=t.morphTexture.clone()),t.instanceColor!==null&&(this.instanceColor=t.instanceColor.clone()),this.count=t.count,t.boundingBox!==null&&(this.boundingBox=t.boundingBox.clone()),t.boundingSphere!==null&&(this.boundingSphere=t.boundingSphere.clone()),this}getColorAt(t,e){e.fromArray(this.instanceColor.array,t*3)}getMatrixAt(t,e){e.fromArray(this.instanceMatrix.array,t*16)}getMorphAt(t,e){let n=e.morphTargetInfluences,i=this.morphTexture.source.data.data,r=n.length+1,o=t*r+1;for(let a=0;a<n.length;a++)n[a]=i[o+a]}raycast(t,e){let n=this.matrixWorld,i=this.count;if(Oo.geometry=this.geometry,Oo.material=this.material,Oo.material!==void 0&&(this.boundingSphere===null&&this.computeBoundingSphere(),Fo.copy(this.boundingSphere),Fo.applyMatrix4(n),t.ray.intersectsSphere(Fo)!==!1))for(let r=0;r<i;r++){this.getMatrixAt(r,zr),Qp.multiplyMatrices(n,zr),Oo.matrixWorld=Qp,Oo.raycast(t,bl);for(let o=0,a=bl.length;o<a;o++){let l=bl[o];l.instanceId=r,l.object=this,e.push(l)}bl.length=0}}setColorAt(t,e){this.instanceColor===null&&(this.instanceColor=new Yi(new Float32Array(this.instanceMatrix.count*3).fill(1),3)),e.toArray(this.instanceColor.array,t*3)}setMatrixAt(t,e){e.toArray(this.instanceMatrix.array,t*16)}setMorphAt(t,e){let n=e.morphTargetInfluences,i=n.length+1;this.morphTexture===null&&(this.morphTexture=new vn(new Float32Array(i*this.count),i,this.count,Rh,In));let r=this.morphTexture.source.data.data,o=0;for(let c=0;c<n.length;c++)o+=n[c];let a=this.geometry.morphTargetsRelative?1:1-o,l=i*t;r[l]=a,r.set(n,l+1)}updateMorphTargets(){}dispose(){return this.dispatchEvent({type:"dispose"}),this.morphTexture!==null&&(this.morphTexture.dispose(),this.morphTexture=null),this}};function Cu(s,t){return s-t}function YM(s,t){return s.z-t.z}function qM(s,t){return t.z-s.z}var hd=class{constructor(){this.index=0,this.pool=[],this.list=[]}push(t,e,n,i){let r=this.pool,o=this.list;this.index>=r.length&&r.push({start:-1,count:-1,z:-1,index:-1});let a=r[this.index];o.push(a),this.index++,a.start=t,a.count=e,a.z=n,a.index=i}reset(){this.list.length=0,this.index=0}},Cn=new Xt,ZM=new Mt(1,1,1),Pu=new er,Sl=new un,Fs=new an,Bo=new w,t0=new w,JM=new w,Iu=new hd,gn=new zt,El=[];function KM(s,t,e=0){let n=t.itemSize;if(s.isInterleavedBufferAttribute||s.array.constructor!==t.array.constructor){let i=s.count;for(let r=0;r<i;r++)for(let o=0;o<n;o++)t.setComponent(r+e,o,s.getComponent(r,o))}else t.array.set(s.array,e*n);t.needsUpdate=!0}function Bs(s,t){if(s.constructor!==t.constructor){let e=Math.min(s.length,t.length);for(let n=0;n<e;n++)t[n]=s[n]}else{let e=Math.min(s.length,t.length);t.set(new s.constructor(s.buffer,0,e))}}var Oc=class extends zt{get maxInstanceCount(){return this._maxInstanceCount}get instanceCount(){return this._instanceInfo.length-this._availableInstanceIds.length}get unusedVertexCount(){return this._maxVertexCount-this._nextVertexStart}get unusedIndexCount(){return this._maxIndexCount-this._nextIndexStart}constructor(t,e,n=e*2,i){super(new $t,i),this.isBatchedMesh=!0,this.perObjectFrustumCulled=!0,this.sortObjects=!0,this.boundingBox=null,this.boundingSphere=null,this.customSort=null,this._instanceInfo=[],this._geometryInfo=[],this._availableInstanceIds=[],this._availableGeometryIds=[],this._nextIndexStart=0,this._nextVertexStart=0,this._geometryCount=0,this._visibilityChanged=!0,this._geometryInitialized=!1,this._maxInstanceCount=t,this._maxVertexCount=e,this._maxIndexCount=n,this._multiDrawCounts=new Int32Array(t),this._multiDrawStarts=new Int32Array(t),this._multiDrawCount=0,this._multiDrawInstances=null,this._matricesTexture=null,this._indirectTexture=null,this._colorsTexture=null,this._initMatricesTexture(),this._initIndirectTexture()}_initMatricesTexture(){let t=Math.sqrt(this._maxInstanceCount*4);t=Math.ceil(t/4)*4,t=Math.max(t,4);let e=new Float32Array(t*t*4),n=new vn(e,t,t,cn,In);this._matricesTexture=n}_initIndirectTexture(){let t=Math.sqrt(this._maxInstanceCount);t=Math.ceil(t);let e=new Uint32Array(t*t),n=new vn(e,t,t,Ba,Gi);this._indirectTexture=n}_initColorsTexture(){let t=Math.sqrt(this._maxInstanceCount);t=Math.ceil(t);let e=new Float32Array(t*t*4).fill(1),n=new vn(e,t,t,cn,In);n.colorSpace=fe.workingColorSpace,this._colorsTexture=n}_initializeGeometry(t){let e=this.geometry,n=this._maxVertexCount,i=this._maxIndexCount;if(this._geometryInitialized===!1){for(let r in t.attributes){let o=t.getAttribute(r),{array:a,itemSize:l,normalized:c}=o,h=new a.constructor(n*l),u=new pe(h,l,c);e.setAttribute(r,u)}if(t.getIndex()!==null){let r=n>65535?new Uint32Array(i):new Uint16Array(i);e.setIndex(new pe(r,1))}this._geometryInitialized=!0}}_validateGeometry(t){let e=this.geometry;if(!!t.getIndex()!=!!e.getIndex())throw new Error('BatchedMesh: All geometries must consistently have "index".');for(let n in e.attributes){if(!t.hasAttribute(n))throw new Error(`BatchedMesh: Added geometry missing "${n}". All geometries must have consistent attributes.`);let i=t.getAttribute(n),r=e.getAttribute(n);if(i.itemSize!==r.itemSize||i.normalized!==r.normalized)throw new Error("BatchedMesh: All attributes must have a consistent itemSize and normalized value.")}}setCustomSort(t){return this.customSort=t,this}computeBoundingBox(){this.boundingBox===null&&(this.boundingBox=new un);let t=this.boundingBox,e=this._instanceInfo;t.makeEmpty();for(let n=0,i=e.length;n<i;n++){if(e[n].active===!1)continue;let r=e[n].geometryIndex;this.getMatrixAt(n,Cn),this.getBoundingBoxAt(r,Sl).applyMatrix4(Cn),t.union(Sl)}}computeBoundingSphere(){this.boundingSphere===null&&(this.boundingSphere=new an);let t=this.boundingSphere,e=this._instanceInfo;t.makeEmpty();for(let n=0,i=e.length;n<i;n++){if(e[n].active===!1)continue;let r=e[n].geometryIndex;this.getMatrixAt(n,Cn),this.getBoundingSphereAt(r,Fs).applyMatrix4(Cn),t.union(Fs)}}addInstance(t){if(this._instanceInfo.length>=this.maxInstanceCount&&this._availableInstanceIds.length===0)throw new Error("BatchedMesh: Maximum item count reached.");let n={visible:!0,active:!0,geometryIndex:t},i=null;this._availableInstanceIds.length>0?(this._availableInstanceIds.sort(Cu),i=this._availableInstanceIds.shift(),this._instanceInfo[i]=n):(i=this._instanceInfo.length,this._instanceInfo.push(n));let r=this._matricesTexture;Cn.identity().toArray(r.image.data,i*16),r.needsUpdate=!0;let o=this._colorsTexture;return o&&(ZM.toArray(o.image.data,i*4),o.needsUpdate=!0),this._visibilityChanged=!0,i}addGeometry(t,e=-1,n=-1){this._initializeGeometry(t),this._validateGeometry(t);let i={vertexStart:-1,vertexCount:-1,reservedVertexCount:-1,indexStart:-1,indexCount:-1,reservedIndexCount:-1,start:-1,count:-1,boundingBox:null,boundingSphere:null,active:!0},r=this._geometryInfo;i.vertexStart=this._nextVertexStart,i.reservedVertexCount=e===-1?t.getAttribute("position").count:e;let o=t.getIndex();if(o!==null&&(i.indexStart=this._nextIndexStart,i.reservedIndexCount=n===-1?o.count:n),i.indexStart!==-1&&i.indexStart+i.reservedIndexCount>this._maxIndexCount||i.vertexStart+i.reservedVertexCount>this._maxVertexCount)throw new Error("BatchedMesh: Reserved space request exceeds the maximum buffer size.");let l;return this._availableGeometryIds.length>0?(this._availableGeometryIds.sort(Cu),l=this._availableGeometryIds.shift(),r[l]=i):(l=this._geometryCount,this._geometryCount++,r.push(i)),this.setGeometryAt(l,t),this._nextIndexStart=i.indexStart+i.reservedIndexCount,this._nextVertexStart=i.vertexStart+i.reservedVertexCount,l}setGeometryAt(t,e){if(t>=this._geometryCount)throw new Error("BatchedMesh: Maximum geometry count reached.");this._validateGeometry(e);let n=this.geometry,i=n.getIndex()!==null,r=n.getIndex(),o=e.getIndex(),a=this._geometryInfo[t];if(i&&o.count>a.reservedIndexCount||e.attributes.position.count>a.reservedVertexCount)throw new Error("BatchedMesh: Reserved space not large enough for provided geometry.");let l=a.vertexStart,c=a.reservedVertexCount;a.vertexCount=e.getAttribute("position").count;for(let h in n.attributes){let u=e.getAttribute(h),d=n.getAttribute(h);KM(u,d,l);let f=u.itemSize;for(let m=u.count,x=c;m<x;m++){let g=l+m;for(let p=0;p<f;p++)d.setComponent(g,p,0)}d.needsUpdate=!0,d.addUpdateRange(l*f,c*f)}if(i){let h=a.indexStart,u=a.reservedIndexCount;a.indexCount=e.getIndex().count;for(let d=0;d<o.count;d++)r.setX(h+d,l+o.getX(d));for(let d=o.count,f=u;d<f;d++)r.setX(h+d,l);r.needsUpdate=!0,r.addUpdateRange(h,a.reservedIndexCount)}return a.start=i?a.indexStart:a.vertexStart,a.count=i?a.indexCount:a.vertexCount,a.boundingBox=null,e.boundingBox!==null&&(a.boundingBox=e.boundingBox.clone()),a.boundingSphere=null,e.boundingSphere!==null&&(a.boundingSphere=e.boundingSphere.clone()),this._visibilityChanged=!0,t}deleteGeometry(t){let e=this._geometryInfo;if(t>=e.length||e[t].active===!1)return this;let n=this._instanceInfo;for(let i=0,r=n.length;i<r;i++)n[i].geometryIndex===t&&this.deleteInstance(i);return e[t].active=!1,this._availableGeometryIds.push(t),this._visibilityChanged=!0,this}deleteInstance(t){let e=this._instanceInfo;return t>=e.length||e[t].active===!1?this:(e[t].active=!1,this._availableInstanceIds.push(t),this._visibilityChanged=!0,this)}optimize(){let t=0,e=0,n=this._geometryInfo,i=n.map((o,a)=>a).sort((o,a)=>n[o].vertexStart-n[a].vertexStart),r=this.geometry;for(let o=0,a=n.length;o<a;o++){let l=i[o],c=n[l];if(c.active!==!1){if(r.index!==null){if(c.indexStart!==e){let{indexStart:h,vertexStart:u,reservedIndexCount:d}=c,f=r.index,m=f.array,x=t-u;for(let g=h;g<h+d;g++)m[g]=m[g]+x;f.array.copyWithin(e,h,h+d),f.addUpdateRange(e,d),c.indexStart=e}e+=c.reservedIndexCount}if(c.vertexStart!==t){let{vertexStart:h,reservedVertexCount:u}=c,d=r.attributes;for(let f in d){let m=d[f],{array:x,itemSize:g}=m;x.copyWithin(t*g,h*g,(h+u)*g),m.addUpdateRange(t*g,u*g)}c.vertexStart=t}t+=c.reservedVertexCount,c.start=r.index?c.indexStart:c.vertexStart,this._nextIndexStart=r.index?c.indexStart+c.reservedIndexCount:0,this._nextVertexStart=c.vertexStart+c.reservedVertexCount}}return this}getBoundingBoxAt(t,e){if(t>=this._geometryCount)return null;let n=this.geometry,i=this._geometryInfo[t];if(i.boundingBox===null){let r=new un,o=n.index,a=n.attributes.position;for(let l=i.start,c=i.start+i.count;l<c;l++){let h=l;o&&(h=o.getX(h)),r.expandByPoint(Bo.fromBufferAttribute(a,h))}i.boundingBox=r}return e.copy(i.boundingBox),e}getBoundingSphereAt(t,e){if(t>=this._geometryCount)return null;let n=this.geometry,i=this._geometryInfo[t];if(i.boundingSphere===null){let r=new an;this.getBoundingBoxAt(t,Sl),Sl.getCenter(r.center);let o=n.index,a=n.attributes.position,l=0;for(let c=i.start,h=i.start+i.count;c<h;c++){let u=c;o&&(u=o.getX(u)),Bo.fromBufferAttribute(a,u),l=Math.max(l,r.center.distanceToSquared(Bo))}r.radius=Math.sqrt(l),i.boundingSphere=r}return e.copy(i.boundingSphere),e}setMatrixAt(t,e){let n=this._instanceInfo,i=this._matricesTexture,r=this._matricesTexture.image.data;return t>=n.length||n[t].active===!1?this:(e.toArray(r,t*16),i.needsUpdate=!0,this)}getMatrixAt(t,e){let n=this._instanceInfo,i=this._matricesTexture.image.data;return t>=n.length||n[t].active===!1?null:e.fromArray(i,t*16)}setColorAt(t,e){this._colorsTexture===null&&this._initColorsTexture();let n=this._colorsTexture,i=this._colorsTexture.image.data,r=this._instanceInfo;return t>=r.length||r[t].active===!1?this:(e.toArray(i,t*4),n.needsUpdate=!0,this)}getColorAt(t,e){let n=this._colorsTexture.image.data,i=this._instanceInfo;return t>=i.length||i[t].active===!1?null:e.fromArray(n,t*4)}setVisibleAt(t,e){let n=this._instanceInfo;return t>=n.length||n[t].active===!1||n[t].visible===e?this:(n[t].visible=e,this._visibilityChanged=!0,this)}getVisibleAt(t){let e=this._instanceInfo;return t>=e.length||e[t].active===!1?!1:e[t].visible}setGeometryIdAt(t,e){let n=this._instanceInfo,i=this._geometryInfo;return t>=n.length||n[t].active===!1||e>=i.length||i[e].active===!1?null:(n[t].geometryIndex=e,this)}getGeometryIdAt(t){let e=this._instanceInfo;return t>=e.length||e[t].active===!1?-1:e[t].geometryIndex}getGeometryRangeAt(t,e={}){if(t<0||t>=this._geometryCount)return null;let n=this._geometryInfo[t];return e.vertexStart=n.vertexStart,e.vertexCount=n.vertexCount,e.reservedVertexCount=n.reservedVertexCount,e.indexStart=n.indexStart,e.indexCount=n.indexCount,e.reservedIndexCount=n.reservedIndexCount,e.start=n.start,e.count=n.count,e}setInstanceCount(t){let e=this._availableInstanceIds,n=this._instanceInfo;for(e.sort(Cu);e[e.length-1]===n.length;)n.pop(),e.pop();if(t<n.length)throw new Error(`BatchedMesh: Instance ids outside the range ${t} are being used. Cannot shrink instance count.`);let i=new Int32Array(t),r=new Int32Array(t);Bs(this._multiDrawCounts,i),Bs(this._multiDrawStarts,r),this._multiDrawCounts=i,this._multiDrawStarts=r,this._maxInstanceCount=t;let o=this._indirectTexture,a=this._matricesTexture,l=this._colorsTexture;o.dispose(),this._initIndirectTexture(),Bs(o.image.data,this._indirectTexture.image.data),a.dispose(),this._initMatricesTexture(),Bs(a.image.data,this._matricesTexture.image.data),l&&(l.dispose(),this._initColorsTexture(),Bs(l.image.data,this._colorsTexture.image.data))}setGeometrySize(t,e){let n=[...this._geometryInfo].filter(a=>a.active);if(Math.max(...n.map(a=>a.vertexStart+a.reservedVertexCount))>t)throw new Error(`BatchedMesh: Geometry vertex values are being used outside the range ${e}. Cannot shrink further.`);if(this.geometry.index&&Math.max(...n.map(l=>l.indexStart+l.reservedIndexCount))>e)throw new Error(`BatchedMesh: Geometry index values are being used outside the range ${e}. Cannot shrink further.`);let r=this.geometry;r.dispose(),this._maxVertexCount=t,this._maxIndexCount=e,this._geometryInitialized&&(this._geometryInitialized=!1,this.geometry=new $t,this._initializeGeometry(r));let o=this.geometry;r.index&&Bs(r.index.array,o.index.array);for(let a in r.attributes)Bs(r.attributes[a].array,o.attributes[a].array)}raycast(t,e){let n=this._instanceInfo,i=this._geometryInfo,r=this.matrixWorld,o=this.geometry;gn.material=this.material,gn.geometry.index=o.index,gn.geometry.attributes=o.attributes,gn.geometry.boundingBox===null&&(gn.geometry.boundingBox=new un),gn.geometry.boundingSphere===null&&(gn.geometry.boundingSphere=new an);for(let a=0,l=n.length;a<l;a++){if(!n[a].visible||!n[a].active)continue;let c=n[a].geometryIndex,h=i[c];gn.geometry.setDrawRange(h.start,h.count),this.getMatrixAt(a,gn.matrixWorld).premultiply(r),this.getBoundingBoxAt(c,gn.geometry.boundingBox),this.getBoundingSphereAt(c,gn.geometry.boundingSphere),gn.raycast(t,El);for(let u=0,d=El.length;u<d;u++){let f=El[u];f.object=this,f.batchId=a,e.push(f)}El.length=0}gn.material=null,gn.geometry.index=null,gn.geometry.attributes={},gn.geometry.setDrawRange(0,1/0)}copy(t){return super.copy(t),this.geometry=t.geometry.clone(),this.perObjectFrustumCulled=t.perObjectFrustumCulled,this.sortObjects=t.sortObjects,this.boundingBox=t.boundingBox!==null?t.boundingBox.clone():null,this.boundingSphere=t.boundingSphere!==null?t.boundingSphere.clone():null,this._geometryInfo=t._geometryInfo.map(e=>({...e,boundingBox:e.boundingBox!==null?e.boundingBox.clone():null,boundingSphere:e.boundingSphere!==null?e.boundingSphere.clone():null})),this._instanceInfo=t._instanceInfo.map(e=>({...e})),this._maxInstanceCount=t._maxInstanceCount,this._maxVertexCount=t._maxVertexCount,this._maxIndexCount=t._maxIndexCount,this._geometryInitialized=t._geometryInitialized,this._geometryCount=t._geometryCount,this._multiDrawCounts=t._multiDrawCounts.slice(),this._multiDrawStarts=t._multiDrawStarts.slice(),this._matricesTexture=t._matricesTexture.clone(),this._matricesTexture.image.data=this._matricesTexture.image.data.slice(),this._colorsTexture!==null&&(this._colorsTexture=t._colorsTexture.clone(),this._colorsTexture.image.data=this._colorsTexture.image.data.slice()),this}dispose(){return this.geometry.dispose(),this._matricesTexture.dispose(),this._matricesTexture=null,this._indirectTexture.dispose(),this._indirectTexture=null,this._colorsTexture!==null&&(this._colorsTexture.dispose(),this._colorsTexture=null),this}onBeforeRender(t,e,n,i,r){if(!this._visibilityChanged&&!this.perObjectFrustumCulled&&!this.sortObjects)return;let o=i.getIndex(),a=o===null?1:o.array.BYTES_PER_ELEMENT,l=this._instanceInfo,c=this._multiDrawStarts,h=this._multiDrawCounts,u=this._geometryInfo,d=this.perObjectFrustumCulled,f=this._indirectTexture,m=f.image.data;d&&(Cn.multiplyMatrices(n.projectionMatrix,n.matrixWorldInverse).multiply(this.matrixWorld),Pu.setFromProjectionMatrix(Cn,t.coordinateSystem));let x=0;if(this.sortObjects){Cn.copy(this.matrixWorld).invert(),Bo.setFromMatrixPosition(n.matrixWorld).applyMatrix4(Cn),t0.set(0,0,-1).transformDirection(n.matrixWorld).transformDirection(Cn);for(let y=0,_=l.length;y<_;y++)if(l[y].visible&&l[y].active){let v=l[y].geometryIndex;this.getMatrixAt(y,Cn),this.getBoundingSphereAt(v,Fs).applyMatrix4(Cn);let R=!1;if(d&&(R=!Pu.intersectsSphere(Fs)),!R){let E=u[v],A=JM.subVectors(Fs.center,Bo).dot(t0);Iu.push(E.start,E.count,A,y)}}let g=Iu.list,p=this.customSort;p===null?g.sort(r.transparent?qM:YM):p.call(this,g,n);for(let y=0,_=g.length;y<_;y++){let v=g[y];c[x]=v.start*a,h[x]=v.count,m[x]=v.index,x++}Iu.reset()}else for(let g=0,p=l.length;g<p;g++)if(l[g].visible&&l[g].active){let y=l[g].geometryIndex,_=!1;if(d&&(this.getMatrixAt(g,Cn),this.getBoundingSphereAt(y,Fs).applyMatrix4(Cn),_=!Pu.intersectsSphere(Fs)),!_){let v=u[y];c[x]=v.start*a,h[x]=v.count,m[x]=g,x++}}f.needsUpdate=!0,this._multiDrawCount=x,this._visibilityChanged=!1}onBeforeShadow(t,e,n,i,r,o){this.onBeforeRender(t,null,i,r,o)}},dn=class extends ln{static get type(){return"LineBasicMaterial"}constructor(t){super(),this.isLineBasicMaterial=!0,this.color=new Mt(16777215),this.map=null,this.linewidth=1,this.linecap="round",this.linejoin="round",this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.linewidth=t.linewidth,this.linecap=t.linecap,this.linejoin=t.linejoin,this.fog=t.fog,this}},Fc=new w,Bc=new w,e0=new Xt,zo=new gi,Tl=new an,Du=new w,n0=new w,_i=class extends ye{constructor(t=new $t,e=new dn){super(),this.isLine=!0,this.type="Line",this.geometry=t,this.material=e,this.updateMorphTargets()}copy(t,e){return super.copy(t,e),this.material=Array.isArray(t.material)?t.material.slice():t.material,this.geometry=t.geometry,this}computeLineDistances(){let t=this.geometry;if(t.index===null){let e=t.attributes.position,n=[0];for(let i=1,r=e.count;i<r;i++)Fc.fromBufferAttribute(e,i-1),Bc.fromBufferAttribute(e,i),n[i]=n[i-1],n[i]+=Fc.distanceTo(Bc);t.setAttribute("lineDistance",new kt(n,1))}else console.warn("THREE.Line.computeLineDistances(): Computation only possible with non-indexed BufferGeometry.");return this}raycast(t,e){let n=this.geometry,i=this.matrixWorld,r=t.params.Line.threshold,o=n.drawRange;if(n.boundingSphere===null&&n.computeBoundingSphere(),Tl.copy(n.boundingSphere),Tl.applyMatrix4(i),Tl.radius+=r,t.ray.intersectsSphere(Tl)===!1)return;e0.copy(i).invert(),zo.copy(t.ray).applyMatrix4(e0);let a=r/((this.scale.x+this.scale.y+this.scale.z)/3),l=a*a,c=this.isLineSegments?2:1,h=n.index,d=n.attributes.position;if(h!==null){let f=Math.max(0,o.start),m=Math.min(h.count,o.start+o.count);for(let x=f,g=m-1;x<g;x+=c){let p=h.getX(x),y=h.getX(x+1),_=wl(this,t,zo,l,p,y);_&&e.push(_)}if(this.isLineLoop){let x=h.getX(m-1),g=h.getX(f),p=wl(this,t,zo,l,x,g);p&&e.push(p)}}else{let f=Math.max(0,o.start),m=Math.min(d.count,o.start+o.count);for(let x=f,g=m-1;x<g;x+=c){let p=wl(this,t,zo,l,x,x+1);p&&e.push(p)}if(this.isLineLoop){let x=wl(this,t,zo,l,m-1,f);x&&e.push(x)}}}updateMorphTargets(){let e=this.geometry.morphAttributes,n=Object.keys(e);if(n.length>0){let i=e[n[0]];if(i!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let r=0,o=i.length;r<o;r++){let a=i[r].name||String(r);this.morphTargetInfluences.push(0),this.morphTargetDictionary[a]=r}}}}};function wl(s,t,e,n,i,r){let o=s.geometry.attributes.position;if(Fc.fromBufferAttribute(o,i),Bc.fromBufferAttribute(o,r),e.distanceSqToSegment(Fc,Bc,Du,n0)>n)return;Du.applyMatrix4(s.matrixWorld);let l=t.ray.origin.distanceTo(Du);if(!(l<t.near||l>t.far))return{distance:l,point:n0.clone().applyMatrix4(s.matrixWorld),index:i,face:null,faceIndex:null,barycoord:null,object:s}}var i0=new w,s0=new w,Kn=class extends _i{constructor(t,e){super(t,e),this.isLineSegments=!0,this.type="LineSegments"}computeLineDistances(){let t=this.geometry;if(t.index===null){let e=t.attributes.position,n=[];for(let i=0,r=e.count;i<r;i+=2)i0.fromBufferAttribute(e,i),s0.fromBufferAttribute(e,i+1),n[i]=i===0?0:n[i-1],n[i+1]=n[i]+i0.distanceTo(s0);t.setAttribute("lineDistance",new kt(n,1))}else console.warn("THREE.LineSegments.computeLineDistances(): Computation only possible with non-indexed BufferGeometry.");return this}},zc=class extends _i{constructor(t,e){super(t,e),this.isLineLoop=!0,this.type="LineLoop"}},xa=class extends ln{static get type(){return"PointsMaterial"}constructor(t){super(),this.isPointsMaterial=!0,this.color=new Mt(16777215),this.map=null,this.alphaMap=null,this.size=1,this.sizeAttenuation=!0,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.alphaMap=t.alphaMap,this.size=t.size,this.sizeAttenuation=t.sizeAttenuation,this.fog=t.fog,this}},r0=new Xt,ud=new gi,Al=new an,Rl=new w,kc=class extends ye{constructor(t=new $t,e=new xa){super(),this.isPoints=!0,this.type="Points",this.geometry=t,this.material=e,this.updateMorphTargets()}copy(t,e){return super.copy(t,e),this.material=Array.isArray(t.material)?t.material.slice():t.material,this.geometry=t.geometry,this}raycast(t,e){let n=this.geometry,i=this.matrixWorld,r=t.params.Points.threshold,o=n.drawRange;if(n.boundingSphere===null&&n.computeBoundingSphere(),Al.copy(n.boundingSphere),Al.applyMatrix4(i),Al.radius+=r,t.ray.intersectsSphere(Al)===!1)return;r0.copy(i).invert(),ud.copy(t.ray).applyMatrix4(r0);let a=r/((this.scale.x+this.scale.y+this.scale.z)/3),l=a*a,c=n.index,u=n.attributes.position;if(c!==null){let d=Math.max(0,o.start),f=Math.min(c.count,o.start+o.count);for(let m=d,x=f;m<x;m++){let g=c.getX(m);Rl.fromBufferAttribute(u,g),o0(Rl,g,l,i,t,e,this)}}else{let d=Math.max(0,o.start),f=Math.min(u.count,o.start+o.count);for(let m=d,x=f;m<x;m++)Rl.fromBufferAttribute(u,m),o0(Rl,m,l,i,t,e,this)}}updateMorphTargets(){let e=this.geometry.morphAttributes,n=Object.keys(e);if(n.length>0){let i=e[n[0]];if(i!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let r=0,o=i.length;r<o;r++){let a=i[r].name||String(r);this.morphTargetInfluences.push(0),this.morphTargetDictionary[a]=r}}}}};function o0(s,t,e,n,i,r,o){let a=ud.distanceSqToPoint(s);if(a<e){let l=new w;ud.closestPointToPoint(s,l),l.applyMatrix4(n);let c=i.ray.origin.distanceTo(l);if(c<i.near||c>i.far)return;r.push({distance:c,distanceToRay:Math.sqrt(a),point:l,index:t,face:null,faceIndex:null,barycoord:null,object:o})}}var dd=class extends $e{constructor(t,e,n,i,r,o,a,l,c){super(t,e,n,i,r,o,a,l,c),this.isVideoTexture=!0,this.minFilter=o!==void 0?o:Ve,this.magFilter=r!==void 0?r:Ve,this.generateMipmaps=!1;let h=this;function u(){h.needsUpdate=!0,t.requestVideoFrameCallback(u)}"requestVideoFrameCallback"in t&&t.requestVideoFrameCallback(u)}clone(){return new this.constructor(this.image).copy(this)}update(){let t=this.image;"requestVideoFrameCallback"in t===!1&&t.readyState>=t.HAVE_CURRENT_DATA&&(this.needsUpdate=!0)}},fd=class extends $e{constructor(t,e){super({width:t,height:e}),this.isFramebufferTexture=!0,this.magFilter=je,this.minFilter=je,this.generateMipmaps=!1,this.needsUpdate=!0}},$r=class extends $e{constructor(t,e,n,i,r,o,a,l,c,h,u,d){super(null,o,a,l,c,h,i,r,u,d),this.isCompressedTexture=!0,this.image={width:e,height:n},this.mipmaps=t,this.flipY=!1,this.generateMipmaps=!1}},pd=class extends $r{constructor(t,e,n,i,r,o){super(t,e,n,r,o),this.isCompressedArrayTexture=!0,this.image.depth=i,this.wrapR=qn,this.layerUpdates=new Set}addLayerUpdate(t){this.layerUpdates.add(t)}clearLayerUpdates(){this.layerUpdates.clear()}},md=class extends $r{constructor(t,e,n){super(void 0,t[0].width,t[0].height,e,n,Vi),this.isCompressedCubeTexture=!0,this.isCubeTexture=!0,this.image=t}},jn=class extends $e{constructor(t,e,n,i,r,o,a,l,c){super(t,e,n,i,r,o,a,l,c),this.isCanvasTexture=!0,this.needsUpdate=!0}},Hn=class{constructor(){this.type="Curve",this.arcLengthDivisions=200}getPoint(){return console.warn("THREE.Curve: .getPoint() not implemented."),null}getPointAt(t,e){let n=this.getUtoTmapping(t);return this.getPoint(n,e)}getPoints(t=5){let e=[];for(let n=0;n<=t;n++)e.push(this.getPoint(n/t));return e}getSpacedPoints(t=5){let e=[];for(let n=0;n<=t;n++)e.push(this.getPointAt(n/t));return e}getLength(){let t=this.getLengths();return t[t.length-1]}getLengths(t=this.arcLengthDivisions){if(this.cacheArcLengths&&this.cacheArcLengths.length===t+1&&!this.needsUpdate)return this.cacheArcLengths;this.needsUpdate=!1;let e=[],n,i=this.getPoint(0),r=0;e.push(0);for(let o=1;o<=t;o++)n=this.getPoint(o/t),r+=n.distanceTo(i),e.push(r),i=n;return this.cacheArcLengths=e,e}updateArcLengths(){this.needsUpdate=!0,this.getLengths()}getUtoTmapping(t,e){let n=this.getLengths(),i=0,r=n.length,o;e?o=e:o=t*n[r-1];let a=0,l=r-1,c;for(;a<=l;)if(i=Math.floor(a+(l-a)/2),c=n[i]-o,c<0)a=i+1;else if(c>0)l=i-1;else{l=i;break}if(i=l,n[i]===o)return i/(r-1);let h=n[i],d=n[i+1]-h,f=(o-h)/d;return(i+f)/(r-1)}getTangent(t,e){let i=t-1e-4,r=t+1e-4;i<0&&(i=0),r>1&&(r=1);let o=this.getPoint(i),a=this.getPoint(r),l=e||(o.isVector2?new nt:new w);return l.copy(a).sub(o).normalize(),l}getTangentAt(t,e){let n=this.getUtoTmapping(t);return this.getTangent(n,e)}computeFrenetFrames(t,e){let n=new w,i=[],r=[],o=[],a=new w,l=new Xt;for(let f=0;f<=t;f++){let m=f/t;i[f]=this.getTangentAt(m,new w)}r[0]=new w,o[0]=new w;let c=Number.MAX_VALUE,h=Math.abs(i[0].x),u=Math.abs(i[0].y),d=Math.abs(i[0].z);h<=c&&(c=h,n.set(1,0,0)),u<=c&&(c=u,n.set(0,1,0)),d<=c&&n.set(0,0,1),a.crossVectors(i[0],n).normalize(),r[0].crossVectors(i[0],a),o[0].crossVectors(i[0],r[0]);for(let f=1;f<=t;f++){if(r[f]=r[f-1].clone(),o[f]=o[f-1].clone(),a.crossVectors(i[f-1],i[f]),a.length()>Number.EPSILON){a.normalize();let m=Math.acos(He(i[f-1].dot(i[f]),-1,1));r[f].applyMatrix4(l.makeRotationAxis(a,m))}o[f].crossVectors(i[f],r[f])}if(e===!0){let f=Math.acos(He(r[0].dot(r[t]),-1,1));f/=t,i[0].dot(a.crossVectors(r[0],r[t]))>0&&(f=-f);for(let m=1;m<=t;m++)r[m].applyMatrix4(l.makeRotationAxis(i[m],f*m)),o[m].crossVectors(i[m],r[m])}return{tangents:i,normals:r,binormals:o}}clone(){return new this.constructor().copy(this)}copy(t){return this.arcLengthDivisions=t.arcLengthDivisions,this}toJSON(){let t={metadata:{version:4.6,type:"Curve",generator:"Curve.toJSON"}};return t.arcLengthDivisions=this.arcLengthDivisions,t.type=this.type,t}fromJSON(t){return this.arcLengthDivisions=t.arcLengthDivisions,this}},to=class extends Hn{constructor(t=0,e=0,n=1,i=1,r=0,o=Math.PI*2,a=!1,l=0){super(),this.isEllipseCurve=!0,this.type="EllipseCurve",this.aX=t,this.aY=e,this.xRadius=n,this.yRadius=i,this.aStartAngle=r,this.aEndAngle=o,this.aClockwise=a,this.aRotation=l}getPoint(t,e=new nt){let n=e,i=Math.PI*2,r=this.aEndAngle-this.aStartAngle,o=Math.abs(r)<Number.EPSILON;for(;r<0;)r+=i;for(;r>i;)r-=i;r<Number.EPSILON&&(o?r=0:r=i),this.aClockwise===!0&&!o&&(r===i?r=-i:r=r-i);let a=this.aStartAngle+t*r,l=this.aX+this.xRadius*Math.cos(a),c=this.aY+this.yRadius*Math.sin(a);if(this.aRotation!==0){let h=Math.cos(this.aRotation),u=Math.sin(this.aRotation),d=l-this.aX,f=c-this.aY;l=d*h-f*u+this.aX,c=d*u+f*h+this.aY}return n.set(l,c)}copy(t){return super.copy(t),this.aX=t.aX,this.aY=t.aY,this.xRadius=t.xRadius,this.yRadius=t.yRadius,this.aStartAngle=t.aStartAngle,this.aEndAngle=t.aEndAngle,this.aClockwise=t.aClockwise,this.aRotation=t.aRotation,this}toJSON(){let t=super.toJSON();return t.aX=this.aX,t.aY=this.aY,t.xRadius=this.xRadius,t.yRadius=this.yRadius,t.aStartAngle=this.aStartAngle,t.aEndAngle=this.aEndAngle,t.aClockwise=this.aClockwise,t.aRotation=this.aRotation,t}fromJSON(t){return super.fromJSON(t),this.aX=t.aX,this.aY=t.aY,this.xRadius=t.xRadius,this.yRadius=t.yRadius,this.aStartAngle=t.aStartAngle,this.aEndAngle=t.aEndAngle,this.aClockwise=t.aClockwise,this.aRotation=t.aRotation,this}},Hc=class extends to{constructor(t,e,n,i,r,o){super(t,e,n,n,i,r,o),this.isArcCurve=!0,this.type="ArcCurve"}};function wf(){let s=0,t=0,e=0,n=0;function i(r,o,a,l){s=r,t=a,e=-3*r+3*o-2*a-l,n=2*r-2*o+a+l}return{initCatmullRom:function(r,o,a,l,c){i(o,a,c*(a-r),c*(l-o))},initNonuniformCatmullRom:function(r,o,a,l,c,h,u){let d=(o-r)/c-(a-r)/(c+h)+(a-o)/h,f=(a-o)/h-(l-o)/(h+u)+(l-a)/u;d*=h,f*=h,i(o,a,d,f)},calc:function(r){let o=r*r,a=o*r;return s+t*r+e*o+n*a}}}var Cl=new w,Lu=new wf,Uu=new wf,Nu=new wf,ri=class extends Hn{constructor(t=[],e=!1,n="centripetal",i=.5){super(),this.isCatmullRomCurve3=!0,this.type="CatmullRomCurve3",this.points=t,this.closed=e,this.curveType=n,this.tension=i}getPoint(t,e=new w){let n=e,i=this.points,r=i.length,o=(r-(this.closed?0:1))*t,a=Math.floor(o),l=o-a;this.closed?a+=a>0?0:(Math.floor(Math.abs(a)/r)+1)*r:l===0&&a===r-1&&(a=r-2,l=1);let c,h;this.closed||a>0?c=i[(a-1)%r]:(Cl.subVectors(i[0],i[1]).add(i[0]),c=Cl);let u=i[a%r],d=i[(a+1)%r];if(this.closed||a+2<r?h=i[(a+2)%r]:(Cl.subVectors(i[r-1],i[r-2]).add(i[r-1]),h=Cl),this.curveType==="centripetal"||this.curveType==="chordal"){let f=this.curveType==="chordal"?.5:.25,m=Math.pow(c.distanceToSquared(u),f),x=Math.pow(u.distanceToSquared(d),f),g=Math.pow(d.distanceToSquared(h),f);x<1e-4&&(x=1),m<1e-4&&(m=x),g<1e-4&&(g=x),Lu.initNonuniformCatmullRom(c.x,u.x,d.x,h.x,m,x,g),Uu.initNonuniformCatmullRom(c.y,u.y,d.y,h.y,m,x,g),Nu.initNonuniformCatmullRom(c.z,u.z,d.z,h.z,m,x,g)}else this.curveType==="catmullrom"&&(Lu.initCatmullRom(c.x,u.x,d.x,h.x,this.tension),Uu.initCatmullRom(c.y,u.y,d.y,h.y,this.tension),Nu.initCatmullRom(c.z,u.z,d.z,h.z,this.tension));return n.set(Lu.calc(l),Uu.calc(l),Nu.calc(l)),n}copy(t){super.copy(t),this.points=[];for(let e=0,n=t.points.length;e<n;e++){let i=t.points[e];this.points.push(i.clone())}return this.closed=t.closed,this.curveType=t.curveType,this.tension=t.tension,this}toJSON(){let t=super.toJSON();t.points=[];for(let e=0,n=this.points.length;e<n;e++){let i=this.points[e];t.points.push(i.toArray())}return t.closed=this.closed,t.curveType=this.curveType,t.tension=this.tension,t}fromJSON(t){super.fromJSON(t),this.points=[];for(let e=0,n=t.points.length;e<n;e++){let i=t.points[e];this.points.push(new w().fromArray(i))}return this.closed=t.closed,this.curveType=t.curveType,this.tension=t.tension,this}};function a0(s,t,e,n,i){let r=(n-t)*.5,o=(i-e)*.5,a=s*s,l=s*a;return(2*e-2*n+r+o)*l+(-3*e+3*n-2*r-o)*a+r*s+e}function jM(s,t){let e=1-s;return e*e*t}function QM(s,t){return 2*(1-s)*s*t}function $M(s,t){return s*s*t}function Qo(s,t,e,n){return jM(s,t)+QM(s,e)+$M(s,n)}function tb(s,t){let e=1-s;return e*e*e*t}function eb(s,t){let e=1-s;return 3*e*e*s*t}function nb(s,t){return 3*(1-s)*s*s*t}function ib(s,t){return s*s*s*t}function $o(s,t,e,n,i){return tb(s,t)+eb(s,e)+nb(s,n)+ib(s,i)}var va=class extends Hn{constructor(t=new nt,e=new nt,n=new nt,i=new nt){super(),this.isCubicBezierCurve=!0,this.type="CubicBezierCurve",this.v0=t,this.v1=e,this.v2=n,this.v3=i}getPoint(t,e=new nt){let n=e,i=this.v0,r=this.v1,o=this.v2,a=this.v3;return n.set($o(t,i.x,r.x,o.x,a.x),$o(t,i.y,r.y,o.y,a.y)),n}copy(t){return super.copy(t),this.v0.copy(t.v0),this.v1.copy(t.v1),this.v2.copy(t.v2),this.v3.copy(t.v3),this}toJSON(){let t=super.toJSON();return t.v0=this.v0.toArray(),t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t.v3=this.v3.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v0.fromArray(t.v0),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this.v3.fromArray(t.v3),this}},Vc=class extends Hn{constructor(t=new w,e=new w,n=new w,i=new w){super(),this.isCubicBezierCurve3=!0,this.type="CubicBezierCurve3",this.v0=t,this.v1=e,this.v2=n,this.v3=i}getPoint(t,e=new w){let n=e,i=this.v0,r=this.v1,o=this.v2,a=this.v3;return n.set($o(t,i.x,r.x,o.x,a.x),$o(t,i.y,r.y,o.y,a.y),$o(t,i.z,r.z,o.z,a.z)),n}copy(t){return super.copy(t),this.v0.copy(t.v0),this.v1.copy(t.v1),this.v2.copy(t.v2),this.v3.copy(t.v3),this}toJSON(){let t=super.toJSON();return t.v0=this.v0.toArray(),t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t.v3=this.v3.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v0.fromArray(t.v0),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this.v3.fromArray(t.v3),this}},_a=class extends Hn{constructor(t=new nt,e=new nt){super(),this.isLineCurve=!0,this.type="LineCurve",this.v1=t,this.v2=e}getPoint(t,e=new nt){let n=e;return t===1?n.copy(this.v2):(n.copy(this.v2).sub(this.v1),n.multiplyScalar(t).add(this.v1)),n}getPointAt(t,e){return this.getPoint(t,e)}getTangent(t,e=new nt){return e.subVectors(this.v2,this.v1).normalize()}getTangentAt(t,e){return this.getTangent(t,e)}copy(t){return super.copy(t),this.v1.copy(t.v1),this.v2.copy(t.v2),this}toJSON(){let t=super.toJSON();return t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this}},Gc=class extends Hn{constructor(t=new w,e=new w){super(),this.isLineCurve3=!0,this.type="LineCurve3",this.v1=t,this.v2=e}getPoint(t,e=new w){let n=e;return t===1?n.copy(this.v2):(n.copy(this.v2).sub(this.v1),n.multiplyScalar(t).add(this.v1)),n}getPointAt(t,e){return this.getPoint(t,e)}getTangent(t,e=new w){return e.subVectors(this.v2,this.v1).normalize()}getTangentAt(t,e){return this.getTangent(t,e)}copy(t){return super.copy(t),this.v1.copy(t.v1),this.v2.copy(t.v2),this}toJSON(){let t=super.toJSON();return t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this}},ya=class extends Hn{constructor(t=new nt,e=new nt,n=new nt){super(),this.isQuadraticBezierCurve=!0,this.type="QuadraticBezierCurve",this.v0=t,this.v1=e,this.v2=n}getPoint(t,e=new nt){let n=e,i=this.v0,r=this.v1,o=this.v2;return n.set(Qo(t,i.x,r.x,o.x),Qo(t,i.y,r.y,o.y)),n}copy(t){return super.copy(t),this.v0.copy(t.v0),this.v1.copy(t.v1),this.v2.copy(t.v2),this}toJSON(){let t=super.toJSON();return t.v0=this.v0.toArray(),t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v0.fromArray(t.v0),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this}},oi=class extends Hn{constructor(t=new w,e=new w,n=new w){super(),this.isQuadraticBezierCurve3=!0,this.type="QuadraticBezierCurve3",this.v0=t,this.v1=e,this.v2=n}getPoint(t,e=new w){let n=e,i=this.v0,r=this.v1,o=this.v2;return n.set(Qo(t,i.x,r.x,o.x),Qo(t,i.y,r.y,o.y),Qo(t,i.z,r.z,o.z)),n}copy(t){return super.copy(t),this.v0.copy(t.v0),this.v1.copy(t.v1),this.v2.copy(t.v2),this}toJSON(){let t=super.toJSON();return t.v0=this.v0.toArray(),t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v0.fromArray(t.v0),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this}},Ma=class extends Hn{constructor(t=[]){super(),this.isSplineCurve=!0,this.type="SplineCurve",this.points=t}getPoint(t,e=new nt){let n=e,i=this.points,r=(i.length-1)*t,o=Math.floor(r),a=r-o,l=i[o===0?o:o-1],c=i[o],h=i[o>i.length-2?i.length-1:o+1],u=i[o>i.length-3?i.length-1:o+2];return n.set(a0(a,l.x,c.x,h.x,u.x),a0(a,l.y,c.y,h.y,u.y)),n}copy(t){super.copy(t),this.points=[];for(let e=0,n=t.points.length;e<n;e++){let i=t.points[e];this.points.push(i.clone())}return this}toJSON(){let t=super.toJSON();t.points=[];for(let e=0,n=this.points.length;e<n;e++){let i=this.points[e];t.points.push(i.toArray())}return t}fromJSON(t){super.fromJSON(t),this.points=[];for(let e=0,n=t.points.length;e<n;e++){let i=t.points[e];this.points.push(new nt().fromArray(i))}return this}},Wc=Object.freeze({__proto__:null,ArcCurve:Hc,CatmullRomCurve3:ri,CubicBezierCurve:va,CubicBezierCurve3:Vc,EllipseCurve:to,LineCurve:_a,LineCurve3:Gc,QuadraticBezierCurve:ya,QuadraticBezierCurve3:oi,SplineCurve:Ma}),Xc=class extends Hn{constructor(){super(),this.type="CurvePath",this.curves=[],this.autoClose=!1}add(t){this.curves.push(t)}closePath(){let t=this.curves[0].getPoint(0),e=this.curves[this.curves.length-1].getPoint(1);if(!t.equals(e)){let n=t.isVector2===!0?"LineCurve":"LineCurve3";this.curves.push(new Wc[n](e,t))}return this}getPoint(t,e){let n=t*this.getLength(),i=this.getCurveLengths(),r=0;for(;r<i.length;){if(i[r]>=n){let o=i[r]-n,a=this.curves[r],l=a.getLength(),c=l===0?0:1-o/l;return a.getPointAt(c,e)}r++}return null}getLength(){let t=this.getCurveLengths();return t[t.length-1]}updateArcLengths(){this.needsUpdate=!0,this.cacheLengths=null,this.getCurveLengths()}getCurveLengths(){if(this.cacheLengths&&this.cacheLengths.length===this.curves.length)return this.cacheLengths;let t=[],e=0;for(let n=0,i=this.curves.length;n<i;n++)e+=this.curves[n].getLength(),t.push(e);return this.cacheLengths=t,t}getSpacedPoints(t=40){let e=[];for(let n=0;n<=t;n++)e.push(this.getPoint(n/t));return this.autoClose&&e.push(e[0]),e}getPoints(t=12){let e=[],n;for(let i=0,r=this.curves;i<r.length;i++){let o=r[i],a=o.isEllipseCurve?t*2:o.isLineCurve||o.isLineCurve3?1:o.isSplineCurve?t*o.points.length:t,l=o.getPoints(a);for(let c=0;c<l.length;c++){let h=l[c];n&&n.equals(h)||(e.push(h),n=h)}}return this.autoClose&&e.length>1&&!e[e.length-1].equals(e[0])&&e.push(e[0]),e}copy(t){super.copy(t),this.curves=[];for(let e=0,n=t.curves.length;e<n;e++){let i=t.curves[e];this.curves.push(i.clone())}return this.autoClose=t.autoClose,this}toJSON(){let t=super.toJSON();t.autoClose=this.autoClose,t.curves=[];for(let e=0,n=this.curves.length;e<n;e++){let i=this.curves[e];t.curves.push(i.toJSON())}return t}fromJSON(t){super.fromJSON(t),this.autoClose=t.autoClose,this.curves=[];for(let e=0,n=t.curves.length;e<n;e++){let i=t.curves[e];this.curves.push(new Wc[i.type]().fromJSON(i))}return this}},rr=class extends Xc{constructor(t){super(),this.type="Path",this.currentPoint=new nt,t&&this.setFromPoints(t)}setFromPoints(t){this.moveTo(t[0].x,t[0].y);for(let e=1,n=t.length;e<n;e++)this.lineTo(t[e].x,t[e].y);return this}moveTo(t,e){return this.currentPoint.set(t,e),this}lineTo(t,e){let n=new _a(this.currentPoint.clone(),new nt(t,e));return this.curves.push(n),this.currentPoint.set(t,e),this}quadraticCurveTo(t,e,n,i){let r=new ya(this.currentPoint.clone(),new nt(t,e),new nt(n,i));return this.curves.push(r),this.currentPoint.set(n,i),this}bezierCurveTo(t,e,n,i,r,o){let a=new va(this.currentPoint.clone(),new nt(t,e),new nt(n,i),new nt(r,o));return this.curves.push(a),this.currentPoint.set(r,o),this}splineThru(t){let e=[this.currentPoint.clone()].concat(t),n=new Ma(e);return this.curves.push(n),this.currentPoint.copy(t[t.length-1]),this}arc(t,e,n,i,r,o){let a=this.currentPoint.x,l=this.currentPoint.y;return this.absarc(t+a,e+l,n,i,r,o),this}absarc(t,e,n,i,r,o){return this.absellipse(t,e,n,n,i,r,o),this}ellipse(t,e,n,i,r,o,a,l){let c=this.currentPoint.x,h=this.currentPoint.y;return this.absellipse(t+c,e+h,n,i,r,o,a,l),this}absellipse(t,e,n,i,r,o,a,l){let c=new to(t,e,n,i,r,o,a,l);if(this.curves.length>0){let u=c.getPoint(0);u.equals(this.currentPoint)||this.lineTo(u.x,u.y)}this.curves.push(c);let h=c.getPoint(1);return this.currentPoint.copy(h),this}copy(t){return super.copy(t),this.currentPoint.copy(t.currentPoint),this}toJSON(){let t=super.toJSON();return t.currentPoint=this.currentPoint.toArray(),t}fromJSON(t){return super.fromJSON(t),this.currentPoint.fromArray(t.currentPoint),this}},ba=class s extends $t{constructor(t=[new nt(0,-.5),new nt(.5,0),new nt(0,.5)],e=12,n=0,i=Math.PI*2){super(),this.type="LatheGeometry",this.parameters={points:t,segments:e,phiStart:n,phiLength:i},e=Math.floor(e),i=He(i,0,Math.PI*2);let r=[],o=[],a=[],l=[],c=[],h=1/e,u=new w,d=new nt,f=new w,m=new w,x=new w,g=0,p=0;for(let y=0;y<=t.length-1;y++)switch(y){case 0:g=t[y+1].x-t[y].x,p=t[y+1].y-t[y].y,f.x=p*1,f.y=-g,f.z=p*0,x.copy(f),f.normalize(),l.push(f.x,f.y,f.z);break;case t.length-1:l.push(x.x,x.y,x.z);break;default:g=t[y+1].x-t[y].x,p=t[y+1].y-t[y].y,f.x=p*1,f.y=-g,f.z=p*0,m.copy(f),f.x+=x.x,f.y+=x.y,f.z+=x.z,f.normalize(),l.push(f.x,f.y,f.z),x.copy(m)}for(let y=0;y<=e;y++){let _=n+y*h*i,v=Math.sin(_),R=Math.cos(_);for(let E=0;E<=t.length-1;E++){u.x=t[E].x*v,u.y=t[E].y,u.z=t[E].x*R,o.push(u.x,u.y,u.z),d.x=y/e,d.y=E/(t.length-1),a.push(d.x,d.y);let A=l[3*E+0]*v,C=l[3*E+1],S=l[3*E+0]*R;c.push(A,C,S)}}for(let y=0;y<e;y++)for(let _=0;_<t.length-1;_++){let v=_+y*t.length,R=v,E=v+t.length,A=v+t.length+1,C=v+1;r.push(R,E,C),r.push(A,C,E)}this.setIndex(r),this.setAttribute("position",new kt(o,3)),this.setAttribute("uv",new kt(a,2)),this.setAttribute("normal",new kt(c,3))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new s(t.points,t.segments,t.phiStart,t.phiLength)}},eo=class s extends ba{constructor(t=1,e=1,n=4,i=8){let r=new rr;r.absarc(0,-e/2,t,Math.PI*1.5,0),r.absarc(0,e/2,t,0,Math.PI*.5),super(r.getPoints(n),i),this.type="CapsuleGeometry",this.parameters={radius:t,length:e,capSegments:n,radialSegments:i}}static fromJSON(t){return new s(t.radius,t.length,t.capSegments,t.radialSegments)}},_s=class s extends $t{constructor(t=1,e=32,n=0,i=Math.PI*2){super(),this.type="CircleGeometry",this.parameters={radius:t,segments:e,thetaStart:n,thetaLength:i},e=Math.max(3,e);let r=[],o=[],a=[],l=[],c=new w,h=new nt;o.push(0,0,0),a.push(0,0,1),l.push(.5,.5);for(let u=0,d=3;u<=e;u++,d+=3){let f=n+u/e*i;c.x=t*Math.cos(f),c.y=t*Math.sin(f),o.push(c.x,c.y,c.z),a.push(0,0,1),h.x=(o[d]/t+1)/2,h.y=(o[d+1]/t+1)/2,l.push(h.x,h.y)}for(let u=1;u<=e;u++)r.push(u,u+1,0);this.setIndex(r),this.setAttribute("position",new kt(o,3)),this.setAttribute("normal",new kt(a,3)),this.setAttribute("uv",new kt(l,2))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new s(t.radius,t.segments,t.thetaStart,t.thetaLength)}},Ne=class s extends $t{constructor(t=1,e=1,n=1,i=32,r=1,o=!1,a=0,l=Math.PI*2){super(),this.type="CylinderGeometry",this.parameters={radiusTop:t,radiusBottom:e,height:n,radialSegments:i,heightSegments:r,openEnded:o,thetaStart:a,thetaLength:l};let c=this;i=Math.floor(i),r=Math.floor(r);let h=[],u=[],d=[],f=[],m=0,x=[],g=n/2,p=0;y(),o===!1&&(t>0&&_(!0),e>0&&_(!1)),this.setIndex(h),this.setAttribute("position",new kt(u,3)),this.setAttribute("normal",new kt(d,3)),this.setAttribute("uv",new kt(f,2));function y(){let v=new w,R=new w,E=0,A=(e-t)/n;for(let C=0;C<=r;C++){let S=[],M=C/r,D=M*(e-t)+t;for(let V=0;V<=i;V++){let F=V/i,K=F*l+a,$=Math.sin(K),U=Math.cos(K);R.x=D*$,R.y=-M*n+g,R.z=D*U,u.push(R.x,R.y,R.z),v.set($,A,U).normalize(),d.push(v.x,v.y,v.z),f.push(F,1-M),S.push(m++)}x.push(S)}for(let C=0;C<i;C++)for(let S=0;S<r;S++){let M=x[S][C],D=x[S+1][C],V=x[S+1][C+1],F=x[S][C+1];(t>0||S!==0)&&(h.push(M,D,F),E+=3),(e>0||S!==r-1)&&(h.push(D,V,F),E+=3)}c.addGroup(p,E,0),p+=E}function _(v){let R=m,E=new nt,A=new w,C=0,S=v===!0?t:e,M=v===!0?1:-1;for(let V=1;V<=i;V++)u.push(0,g*M,0),d.push(0,M,0),f.push(.5,.5),m++;let D=m;for(let V=0;V<=i;V++){let K=V/i*l+a,$=Math.cos(K),U=Math.sin(K);A.x=S*U,A.y=g*M,A.z=S*$,u.push(A.x,A.y,A.z),d.push(0,M,0),E.x=$*.5+.5,E.y=U*.5*M+.5,f.push(E.x,E.y),m++}for(let V=0;V<i;V++){let F=R+V,K=D+V;v===!0?h.push(K,K+1,F):h.push(K+1,K,F),C+=3}c.addGroup(p,C,v===!0?1:2),p+=C}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new s(t.radiusTop,t.radiusBottom,t.height,t.radialSegments,t.heightSegments,t.openEnded,t.thetaStart,t.thetaLength)}},ys=class s extends Ne{constructor(t=1,e=1,n=32,i=1,r=!1,o=0,a=Math.PI*2){super(0,t,e,n,i,r,o,a),this.type="ConeGeometry",this.parameters={radius:t,height:e,radialSegments:n,heightSegments:i,openEnded:r,thetaStart:o,thetaLength:a}}static fromJSON(t){return new s(t.radius,t.height,t.radialSegments,t.heightSegments,t.openEnded,t.thetaStart,t.thetaLength)}},Ms=class s extends $t{constructor(t=[],e=[],n=1,i=0){super(),this.type="PolyhedronGeometry",this.parameters={vertices:t,indices:e,radius:n,detail:i};let r=[],o=[];a(i),c(n),h(),this.setAttribute("position",new kt(r,3)),this.setAttribute("normal",new kt(r.slice(),3)),this.setAttribute("uv",new kt(o,2)),i===0?this.computeVertexNormals():this.normalizeNormals();function a(y){let _=new w,v=new w,R=new w;for(let E=0;E<e.length;E+=3)f(e[E+0],_),f(e[E+1],v),f(e[E+2],R),l(_,v,R,y)}function l(y,_,v,R){let E=R+1,A=[];for(let C=0;C<=E;C++){A[C]=[];let S=y.clone().lerp(v,C/E),M=_.clone().lerp(v,C/E),D=E-C;for(let V=0;V<=D;V++)V===0&&C===E?A[C][V]=S:A[C][V]=S.clone().lerp(M,V/D)}for(let C=0;C<E;C++)for(let S=0;S<2*(E-C)-1;S++){let M=Math.floor(S/2);S%2===0?(d(A[C][M+1]),d(A[C+1][M]),d(A[C][M])):(d(A[C][M+1]),d(A[C+1][M+1]),d(A[C+1][M]))}}function c(y){let _=new w;for(let v=0;v<r.length;v+=3)_.x=r[v+0],_.y=r[v+1],_.z=r[v+2],_.normalize().multiplyScalar(y),r[v+0]=_.x,r[v+1]=_.y,r[v+2]=_.z}function h(){let y=new w;for(let _=0;_<r.length;_+=3){y.x=r[_+0],y.y=r[_+1],y.z=r[_+2];let v=g(y)/2/Math.PI+.5,R=p(y)/Math.PI+.5;o.push(v,1-R)}m(),u()}function u(){for(let y=0;y<o.length;y+=6){let _=o[y+0],v=o[y+2],R=o[y+4],E=Math.max(_,v,R),A=Math.min(_,v,R);E>.9&&A<.1&&(_<.2&&(o[y+0]+=1),v<.2&&(o[y+2]+=1),R<.2&&(o[y+4]+=1))}}function d(y){r.push(y.x,y.y,y.z)}function f(y,_){let v=y*3;_.x=t[v+0],_.y=t[v+1],_.z=t[v+2]}function m(){let y=new w,_=new w,v=new w,R=new w,E=new nt,A=new nt,C=new nt;for(let S=0,M=0;S<r.length;S+=9,M+=6){y.set(r[S+0],r[S+1],r[S+2]),_.set(r[S+3],r[S+4],r[S+5]),v.set(r[S+6],r[S+7],r[S+8]),E.set(o[M+0],o[M+1]),A.set(o[M+2],o[M+3]),C.set(o[M+4],o[M+5]),R.copy(y).add(_).add(v).divideScalar(3);let D=g(R);x(E,M+0,y,D),x(A,M+2,_,D),x(C,M+4,v,D)}}function x(y,_,v,R){R<0&&y.x===1&&(o[_]=y.x-1),v.x===0&&v.z===0&&(o[_]=R/2/Math.PI+.5)}function g(y){return Math.atan2(y.z,-y.x)}function p(y){return Math.atan2(-y.y,Math.sqrt(y.x*y.x+y.z*y.z))}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new s(t.vertices,t.indices,t.radius,t.details)}},Yc=class s extends Ms{constructor(t=1,e=0){let n=(1+Math.sqrt(5))/2,i=1/n,r=[-1,-1,-1,-1,-1,1,-1,1,-1,-1,1,1,1,-1,-1,1,-1,1,1,1,-1,1,1,1,0,-i,-n,0,-i,n,0,i,-n,0,i,n,-i,-n,0,-i,n,0,i,-n,0,i,n,0,-n,0,-i,n,0,-i,-n,0,i,n,0,i],o=[3,11,7,3,7,15,3,15,13,7,19,17,7,17,6,7,6,15,17,4,8,17,8,10,17,10,6,8,0,16,8,16,2,8,2,10,0,12,1,0,1,18,0,18,16,6,10,2,6,2,13,6,13,15,2,16,18,2,18,3,2,3,13,18,1,9,18,9,11,18,11,3,4,14,12,4,12,0,4,0,8,11,9,5,11,5,19,11,19,7,19,5,14,19,14,4,19,4,17,1,12,14,1,14,5,1,5,9];super(r,o,t,e),this.type="DodecahedronGeometry",this.parameters={radius:t,detail:e}}static fromJSON(t){return new s(t.radius,t.detail)}},Pl=new w,Il=new w,Ou=new w,Dl=new di,qc=class extends $t{constructor(t=null,e=1){if(super(),this.type="EdgesGeometry",this.parameters={geometry:t,thresholdAngle:e},t!==null){let i=Math.pow(10,4),r=Math.cos(Qs*e),o=t.getIndex(),a=t.getAttribute("position"),l=o?o.count:a.count,c=[0,0,0],h=["a","b","c"],u=new Array(3),d={},f=[];for(let m=0;m<l;m+=3){o?(c[0]=o.getX(m),c[1]=o.getX(m+1),c[2]=o.getX(m+2)):(c[0]=m,c[1]=m+1,c[2]=m+2);let{a:x,b:g,c:p}=Dl;if(x.fromBufferAttribute(a,c[0]),g.fromBufferAttribute(a,c[1]),p.fromBufferAttribute(a,c[2]),Dl.getNormal(Ou),u[0]=`${Math.round(x.x*i)},${Math.round(x.y*i)},${Math.round(x.z*i)}`,u[1]=`${Math.round(g.x*i)},${Math.round(g.y*i)},${Math.round(g.z*i)}`,u[2]=`${Math.round(p.x*i)},${Math.round(p.y*i)},${Math.round(p.z*i)}`,!(u[0]===u[1]||u[1]===u[2]||u[2]===u[0]))for(let y=0;y<3;y++){let _=(y+1)%3,v=u[y],R=u[_],E=Dl[h[y]],A=Dl[h[_]],C=`${v}_${R}`,S=`${R}_${v}`;S in d&&d[S]?(Ou.dot(d[S].normal)<=r&&(f.push(E.x,E.y,E.z),f.push(A.x,A.y,A.z)),d[S]=null):C in d||(d[C]={index0:c[y],index1:c[_],normal:Ou.clone()})}}for(let m in d)if(d[m]){let{index0:x,index1:g}=d[m];Pl.fromBufferAttribute(a,x),Il.fromBufferAttribute(a,g),f.push(Pl.x,Pl.y,Pl.z),f.push(Il.x,Il.y,Il.z)}this.setAttribute("position",new kt(f,3))}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}},Qe=class extends rr{constructor(t){super(t),this.uuid=zn(),this.type="Shape",this.holes=[]}getPointsHoles(t){let e=[];for(let n=0,i=this.holes.length;n<i;n++)e[n]=this.holes[n].getPoints(t);return e}extractPoints(t){return{shape:this.getPoints(t),holes:this.getPointsHoles(t)}}copy(t){super.copy(t),this.holes=[];for(let e=0,n=t.holes.length;e<n;e++){let i=t.holes[e];this.holes.push(i.clone())}return this}toJSON(){let t=super.toJSON();t.uuid=this.uuid,t.holes=[];for(let e=0,n=this.holes.length;e<n;e++){let i=this.holes[e];t.holes.push(i.toJSON())}return t}fromJSON(t){super.fromJSON(t),this.uuid=t.uuid,this.holes=[];for(let e=0,n=t.holes.length;e<n;e++){let i=t.holes[e];this.holes.push(new rr().fromJSON(i))}return this}},sb={triangulate:function(s,t,e=2){let n=t&&t.length,i=n?t[0]*e:s.length,r=Tm(s,0,i,e,!0),o=[];if(!r||r.next===r.prev)return o;let a,l,c,h,u,d,f;if(n&&(r=cb(s,t,r,e)),s.length>80*e){a=c=s[0],l=h=s[1];for(let m=e;m<i;m+=e)u=s[m],d=s[m+1],u<a&&(a=u),d<l&&(l=d),u>c&&(c=u),d>h&&(h=d);f=Math.max(c-a,h-l),f=f!==0?32767/f:0}return Sa(r,o,e,a,l,f,0),o}};function Tm(s,t,e,n,i){let r,o;if(i===yb(s,t,e,n)>0)for(r=t;r<e;r+=n)o=l0(r,s[r],s[r+1],o);else for(r=e-n;r>=t;r-=n)o=l0(r,s[r],s[r+1],o);return o&&Lh(o,o.next)&&(Ta(o),o=o.next),o}function or(s,t){if(!s)return s;t||(t=s);let e=s,n;do if(n=!1,!e.steiner&&(Lh(e,e.next)||Fe(e.prev,e,e.next)===0)){if(Ta(e),e=t=e.prev,e===e.next)break;n=!0}else e=e.next;while(n||e!==t);return t}function Sa(s,t,e,n,i,r,o){if(!s)return;!o&&r&&pb(s,n,i,r);let a=s,l,c;for(;s.prev!==s.next;){if(l=s.prev,c=s.next,r?ob(s,n,i,r):rb(s)){t.push(l.i/e|0),t.push(s.i/e|0),t.push(c.i/e|0),Ta(s),s=c.next,a=c.next;continue}if(s=c,s===a){o?o===1?(s=ab(or(s),t,e),Sa(s,t,e,n,i,r,2)):o===2&&lb(s,t,e,n,i,r):Sa(or(s),t,e,n,i,r,1);break}}}function rb(s){let t=s.prev,e=s,n=s.next;if(Fe(t,e,n)>=0)return!1;let i=t.x,r=e.x,o=n.x,a=t.y,l=e.y,c=n.y,h=i<r?i<o?i:o:r<o?r:o,u=a<l?a<c?a:c:l<c?l:c,d=i>r?i>o?i:o:r>o?r:o,f=a>l?a>c?a:c:l>c?l:c,m=n.next;for(;m!==t;){if(m.x>=h&&m.x<=d&&m.y>=u&&m.y<=f&&Gr(i,a,r,l,o,c,m.x,m.y)&&Fe(m.prev,m,m.next)>=0)return!1;m=m.next}return!0}function ob(s,t,e,n){let i=s.prev,r=s,o=s.next;if(Fe(i,r,o)>=0)return!1;let a=i.x,l=r.x,c=o.x,h=i.y,u=r.y,d=o.y,f=a<l?a<c?a:c:l<c?l:c,m=h<u?h<d?h:d:u<d?u:d,x=a>l?a>c?a:c:l>c?l:c,g=h>u?h>d?h:d:u>d?u:d,p=gd(f,m,t,e,n),y=gd(x,g,t,e,n),_=s.prevZ,v=s.nextZ;for(;_&&_.z>=p&&v&&v.z<=y;){if(_.x>=f&&_.x<=x&&_.y>=m&&_.y<=g&&_!==i&&_!==o&&Gr(a,h,l,u,c,d,_.x,_.y)&&Fe(_.prev,_,_.next)>=0||(_=_.prevZ,v.x>=f&&v.x<=x&&v.y>=m&&v.y<=g&&v!==i&&v!==o&&Gr(a,h,l,u,c,d,v.x,v.y)&&Fe(v.prev,v,v.next)>=0))return!1;v=v.nextZ}for(;_&&_.z>=p;){if(_.x>=f&&_.x<=x&&_.y>=m&&_.y<=g&&_!==i&&_!==o&&Gr(a,h,l,u,c,d,_.x,_.y)&&Fe(_.prev,_,_.next)>=0)return!1;_=_.prevZ}for(;v&&v.z<=y;){if(v.x>=f&&v.x<=x&&v.y>=m&&v.y<=g&&v!==i&&v!==o&&Gr(a,h,l,u,c,d,v.x,v.y)&&Fe(v.prev,v,v.next)>=0)return!1;v=v.nextZ}return!0}function ab(s,t,e){let n=s;do{let i=n.prev,r=n.next.next;!Lh(i,r)&&wm(i,n,n.next,r)&&Ea(i,r)&&Ea(r,i)&&(t.push(i.i/e|0),t.push(n.i/e|0),t.push(r.i/e|0),Ta(n),Ta(n.next),n=s=r),n=n.next}while(n!==s);return or(n)}function lb(s,t,e,n,i,r){let o=s;do{let a=o.next.next;for(;a!==o.prev;){if(o.i!==a.i&&xb(o,a)){let l=Am(o,a);o=or(o,o.next),l=or(l,l.next),Sa(o,t,e,n,i,r,0),Sa(l,t,e,n,i,r,0);return}a=a.next}o=o.next}while(o!==s)}function cb(s,t,e,n){let i=[],r,o,a,l,c;for(r=0,o=t.length;r<o;r++)a=t[r]*n,l=r<o-1?t[r+1]*n:s.length,c=Tm(s,a,l,n,!1),c===c.next&&(c.steiner=!0),i.push(gb(c));for(i.sort(hb),r=0;r<i.length;r++)e=ub(i[r],e);return e}function hb(s,t){return s.x-t.x}function ub(s,t){let e=db(s,t);if(!e)return t;let n=Am(e,s);return or(n,n.next),or(e,e.next)}function db(s,t){let e=t,n=-1/0,i,r=s.x,o=s.y;do{if(o<=e.y&&o>=e.next.y&&e.next.y!==e.y){let d=e.x+(o-e.y)*(e.next.x-e.x)/(e.next.y-e.y);if(d<=r&&d>n&&(n=d,i=e.x<e.next.x?e:e.next,d===r))return i}e=e.next}while(e!==t);if(!i)return null;let a=i,l=i.x,c=i.y,h=1/0,u;e=i;do r>=e.x&&e.x>=l&&r!==e.x&&Gr(o<c?r:n,o,l,c,o<c?n:r,o,e.x,e.y)&&(u=Math.abs(o-e.y)/(r-e.x),Ea(e,s)&&(u<h||u===h&&(e.x>i.x||e.x===i.x&&fb(i,e)))&&(i=e,h=u)),e=e.next;while(e!==a);return i}function fb(s,t){return Fe(s.prev,s,t.prev)<0&&Fe(t.next,s,s.next)<0}function pb(s,t,e,n){let i=s;do i.z===0&&(i.z=gd(i.x,i.y,t,e,n)),i.prevZ=i.prev,i.nextZ=i.next,i=i.next;while(i!==s);i.prevZ.nextZ=null,i.prevZ=null,mb(i)}function mb(s){let t,e,n,i,r,o,a,l,c=1;do{for(e=s,s=null,r=null,o=0;e;){for(o++,n=e,a=0,t=0;t<c&&(a++,n=n.nextZ,!!n);t++);for(l=c;a>0||l>0&&n;)a!==0&&(l===0||!n||e.z<=n.z)?(i=e,e=e.nextZ,a--):(i=n,n=n.nextZ,l--),r?r.nextZ=i:s=i,i.prevZ=r,r=i;e=n}r.nextZ=null,c*=2}while(o>1);return s}function gd(s,t,e,n,i){return s=(s-e)*i|0,t=(t-n)*i|0,s=(s|s<<8)&16711935,s=(s|s<<4)&252645135,s=(s|s<<2)&858993459,s=(s|s<<1)&1431655765,t=(t|t<<8)&16711935,t=(t|t<<4)&252645135,t=(t|t<<2)&858993459,t=(t|t<<1)&1431655765,s|t<<1}function gb(s){let t=s,e=s;do(t.x<e.x||t.x===e.x&&t.y<e.y)&&(e=t),t=t.next;while(t!==s);return e}function Gr(s,t,e,n,i,r,o,a){return(i-o)*(t-a)>=(s-o)*(r-a)&&(s-o)*(n-a)>=(e-o)*(t-a)&&(e-o)*(r-a)>=(i-o)*(n-a)}function xb(s,t){return s.next.i!==t.i&&s.prev.i!==t.i&&!vb(s,t)&&(Ea(s,t)&&Ea(t,s)&&_b(s,t)&&(Fe(s.prev,s,t.prev)||Fe(s,t.prev,t))||Lh(s,t)&&Fe(s.prev,s,s.next)>0&&Fe(t.prev,t,t.next)>0)}function Fe(s,t,e){return(t.y-s.y)*(e.x-t.x)-(t.x-s.x)*(e.y-t.y)}function Lh(s,t){return s.x===t.x&&s.y===t.y}function wm(s,t,e,n){let i=Ul(Fe(s,t,e)),r=Ul(Fe(s,t,n)),o=Ul(Fe(e,n,s)),a=Ul(Fe(e,n,t));return!!(i!==r&&o!==a||i===0&&Ll(s,e,t)||r===0&&Ll(s,n,t)||o===0&&Ll(e,s,n)||a===0&&Ll(e,t,n))}function Ll(s,t,e){return t.x<=Math.max(s.x,e.x)&&t.x>=Math.min(s.x,e.x)&&t.y<=Math.max(s.y,e.y)&&t.y>=Math.min(s.y,e.y)}function Ul(s){return s>0?1:s<0?-1:0}function vb(s,t){let e=s;do{if(e.i!==s.i&&e.next.i!==s.i&&e.i!==t.i&&e.next.i!==t.i&&wm(e,e.next,s,t))return!0;e=e.next}while(e!==s);return!1}function Ea(s,t){return Fe(s.prev,s,s.next)<0?Fe(s,t,s.next)>=0&&Fe(s,s.prev,t)>=0:Fe(s,t,s.prev)<0||Fe(s,s.next,t)<0}function _b(s,t){let e=s,n=!1,i=(s.x+t.x)/2,r=(s.y+t.y)/2;do e.y>r!=e.next.y>r&&e.next.y!==e.y&&i<(e.next.x-e.x)*(r-e.y)/(e.next.y-e.y)+e.x&&(n=!n),e=e.next;while(e!==s);return n}function Am(s,t){let e=new xd(s.i,s.x,s.y),n=new xd(t.i,t.x,t.y),i=s.next,r=t.prev;return s.next=t,t.prev=s,e.next=i,i.prev=e,n.next=e,e.prev=n,r.next=n,n.prev=r,n}function l0(s,t,e,n){let i=new xd(s,t,e);return n?(i.next=n.next,i.prev=n,n.next.prev=i,n.next=i):(i.prev=i,i.next=i),i}function Ta(s){s.next.prev=s.prev,s.prev.next=s.next,s.prevZ&&(s.prevZ.nextZ=s.nextZ),s.nextZ&&(s.nextZ.prevZ=s.prevZ)}function xd(s,t,e){this.i=s,this.x=t,this.y=e,this.prev=null,this.next=null,this.z=0,this.prevZ=null,this.nextZ=null,this.steiner=!1}function yb(s,t,e,n){let i=0;for(let r=t,o=e-n;r<e;r+=n)i+=(s[o]-s[r])*(s[r+1]+s[o+1]),o=r;return i}var mi=class s{static area(t){let e=t.length,n=0;for(let i=e-1,r=0;r<e;i=r++)n+=t[i].x*t[r].y-t[r].x*t[i].y;return n*.5}static isClockWise(t){return s.area(t)<0}static triangulateShape(t,e){let n=[],i=[],r=[];c0(t),h0(n,t);let o=t.length;e.forEach(c0);for(let l=0;l<e.length;l++)i.push(o),o+=e[l].length,h0(n,e[l]);let a=sb.triangulate(n,i);for(let l=0;l<a.length;l+=3)r.push(a.slice(l,l+3));return r}};function c0(s){let t=s.length;t>2&&s[t-1].equals(s[0])&&s.pop()}function h0(s,t){for(let e=0;e<t.length;e++)s.push(t[e].x),s.push(t[e].y)}var yi=class s extends $t{constructor(t=new Qe([new nt(.5,.5),new nt(-.5,.5),new nt(-.5,-.5),new nt(.5,-.5)]),e={}){super(),this.type="ExtrudeGeometry",this.parameters={shapes:t,options:e},t=Array.isArray(t)?t:[t];let n=this,i=[],r=[];for(let a=0,l=t.length;a<l;a++){let c=t[a];o(c)}this.setAttribute("position",new kt(i,3)),this.setAttribute("uv",new kt(r,2)),this.computeVertexNormals();function o(a){let l=[],c=e.curveSegments!==void 0?e.curveSegments:12,h=e.steps!==void 0?e.steps:1,u=e.depth!==void 0?e.depth:1,d=e.bevelEnabled!==void 0?e.bevelEnabled:!0,f=e.bevelThickness!==void 0?e.bevelThickness:.2,m=e.bevelSize!==void 0?e.bevelSize:f-.1,x=e.bevelOffset!==void 0?e.bevelOffset:0,g=e.bevelSegments!==void 0?e.bevelSegments:3,p=e.extrudePath,y=e.UVGenerator!==void 0?e.UVGenerator:Mb,_,v=!1,R,E,A,C;p&&(_=p.getSpacedPoints(h),v=!0,d=!1,R=p.computeFrenetFrames(h,!1),E=new w,A=new w,C=new w),d||(g=0,f=0,m=0,x=0);let S=a.extractPoints(c),M=S.shape,D=S.holes;if(!mi.isClockWise(M)){M=M.reverse();for(let G=0,Y=D.length;G<Y;G++){let P=D[G];mi.isClockWise(P)&&(D[G]=P.reverse())}}let F=mi.triangulateShape(M,D),K=M;for(let G=0,Y=D.length;G<Y;G++){let P=D[G];M=M.concat(P)}function $(G,Y,P){return Y||console.error("THREE.ExtrudeGeometry: vec does not exist"),G.clone().addScaledVector(Y,P)}let U=M.length,B=F.length;function L(G,Y,P){let ht,tt,ut,rt=G.x-Y.x,It=G.y-Y.y,Et=P.x-G.x,I=P.y-G.y,T=rt*rt+It*It,Z=rt*I-It*Et;if(Math.abs(Z)>Number.EPSILON){let et=Math.sqrt(T),pt=Math.sqrt(Et*Et+I*I),lt=Y.x-It/et,Nt=Y.y+rt/et,Rt=P.x-I/pt,Lt=P.y+Et/pt,Kt=((Rt-lt)*I-(Lt-Nt)*Et)/(rt*I-It*Et);ht=lt+rt*Kt-G.x,tt=Nt+It*Kt-G.y;let vt=ht*ht+tt*tt;if(vt<=2)return new nt(ht,tt);ut=Math.sqrt(vt/2)}else{let et=!1;rt>Number.EPSILON?Et>Number.EPSILON&&(et=!0):rt<-Number.EPSILON?Et<-Number.EPSILON&&(et=!0):Math.sign(It)===Math.sign(I)&&(et=!0),et?(ht=-It,tt=rt,ut=Math.sqrt(T)):(ht=rt,tt=It,ut=Math.sqrt(T/2))}return new nt(ht/ut,tt/ut)}let J=[];for(let G=0,Y=K.length,P=Y-1,ht=G+1;G<Y;G++,P++,ht++)P===Y&&(P=0),ht===Y&&(ht=0),J[G]=L(K[G],K[P],K[ht]);let st=[],j,dt=J.concat();for(let G=0,Y=D.length;G<Y;G++){let P=D[G];j=[];for(let ht=0,tt=P.length,ut=tt-1,rt=ht+1;ht<tt;ht++,ut++,rt++)ut===tt&&(ut=0),rt===tt&&(rt=0),j[ht]=L(P[ht],P[ut],P[rt]);st.push(j),dt=dt.concat(j)}for(let G=0;G<g;G++){let Y=G/g,P=f*Math.cos(Y*Math.PI/2),ht=m*Math.sin(Y*Math.PI/2)+x;for(let tt=0,ut=K.length;tt<ut;tt++){let rt=$(K[tt],J[tt],ht);ct(rt.x,rt.y,-P)}for(let tt=0,ut=D.length;tt<ut;tt++){let rt=D[tt];j=st[tt];for(let It=0,Et=rt.length;It<Et;It++){let I=$(rt[It],j[It],ht);ct(I.x,I.y,-P)}}}let _t=m+x;for(let G=0;G<U;G++){let Y=d?$(M[G],dt[G],_t):M[G];v?(A.copy(R.normals[0]).multiplyScalar(Y.x),E.copy(R.binormals[0]).multiplyScalar(Y.y),C.copy(_[0]).add(A).add(E),ct(C.x,C.y,C.z)):ct(Y.x,Y.y,0)}for(let G=1;G<=h;G++)for(let Y=0;Y<U;Y++){let P=d?$(M[Y],dt[Y],_t):M[Y];v?(A.copy(R.normals[G]).multiplyScalar(P.x),E.copy(R.binormals[G]).multiplyScalar(P.y),C.copy(_[G]).add(A).add(E),ct(C.x,C.y,C.z)):ct(P.x,P.y,u/h*G)}for(let G=g-1;G>=0;G--){let Y=G/g,P=f*Math.cos(Y*Math.PI/2),ht=m*Math.sin(Y*Math.PI/2)+x;for(let tt=0,ut=K.length;tt<ut;tt++){let rt=$(K[tt],J[tt],ht);ct(rt.x,rt.y,u+P)}for(let tt=0,ut=D.length;tt<ut;tt++){let rt=D[tt];j=st[tt];for(let It=0,Et=rt.length;It<Et;It++){let I=$(rt[It],j[It],ht);v?ct(I.x,I.y+_[h-1].y,_[h-1].x+P):ct(I.x,I.y,u+P)}}}q(),at();function q(){let G=i.length/3;if(d){let Y=0,P=U*Y;for(let ht=0;ht<B;ht++){let tt=F[ht];yt(tt[2]+P,tt[1]+P,tt[0]+P)}Y=h+g*2,P=U*Y;for(let ht=0;ht<B;ht++){let tt=F[ht];yt(tt[0]+P,tt[1]+P,tt[2]+P)}}else{for(let Y=0;Y<B;Y++){let P=F[Y];yt(P[2],P[1],P[0])}for(let Y=0;Y<B;Y++){let P=F[Y];yt(P[0]+U*h,P[1]+U*h,P[2]+U*h)}}n.addGroup(G,i.length/3-G,0)}function at(){let G=i.length/3,Y=0;mt(K,Y),Y+=K.length;for(let P=0,ht=D.length;P<ht;P++){let tt=D[P];mt(tt,Y),Y+=tt.length}n.addGroup(G,i.length/3-G,1)}function mt(G,Y){let P=G.length;for(;--P>=0;){let ht=P,tt=P-1;tt<0&&(tt=G.length-1);for(let ut=0,rt=h+g*2;ut<rt;ut++){let It=U*ut,Et=U*(ut+1),I=Y+ht+It,T=Y+tt+It,Z=Y+tt+Et,et=Y+ht+Et;Q(I,T,Z,et)}}}function ct(G,Y,P){l.push(G),l.push(Y),l.push(P)}function yt(G,Y,P){St(G),St(Y),St(P);let ht=i.length/3,tt=y.generateTopUV(n,i,ht-3,ht-2,ht-1);ft(tt[0]),ft(tt[1]),ft(tt[2])}function Q(G,Y,P,ht){St(G),St(Y),St(ht),St(Y),St(P),St(ht);let tt=i.length/3,ut=y.generateSideWallUV(n,i,tt-6,tt-3,tt-2,tt-1);ft(ut[0]),ft(ut[1]),ft(ut[3]),ft(ut[1]),ft(ut[2]),ft(ut[3])}function St(G){i.push(l[G*3+0]),i.push(l[G*3+1]),i.push(l[G*3+2])}function ft(G){r.push(G.x),r.push(G.y)}}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}toJSON(){let t=super.toJSON(),e=this.parameters.shapes,n=this.parameters.options;return bb(e,n,t)}static fromJSON(t,e){let n=[];for(let r=0,o=t.shapes.length;r<o;r++){let a=e[t.shapes[r]];n.push(a)}let i=t.options.extrudePath;return i!==void 0&&(t.options.extrudePath=new Wc[i.type]().fromJSON(i)),new s(n,t.options)}},Mb={generateTopUV:function(s,t,e,n,i){let r=t[e*3],o=t[e*3+1],a=t[n*3],l=t[n*3+1],c=t[i*3],h=t[i*3+1];return[new nt(r,o),new nt(a,l),new nt(c,h)]},generateSideWallUV:function(s,t,e,n,i,r){let o=t[e*3],a=t[e*3+1],l=t[e*3+2],c=t[n*3],h=t[n*3+1],u=t[n*3+2],d=t[i*3],f=t[i*3+1],m=t[i*3+2],x=t[r*3],g=t[r*3+1],p=t[r*3+2];return Math.abs(a-h)<Math.abs(o-c)?[new nt(o,1-l),new nt(c,1-u),new nt(d,1-m),new nt(x,1-p)]:[new nt(a,1-l),new nt(h,1-u),new nt(f,1-m),new nt(g,1-p)]}};function bb(s,t,e){if(e.shapes=[],Array.isArray(s))for(let n=0,i=s.length;n<i;n++){let r=s[n];e.shapes.push(r.uuid)}else e.shapes.push(s.uuid);return e.options=Object.assign({},t),t.extrudePath!==void 0&&(e.options.extrudePath=t.extrudePath.toJSON()),e}var ar=class s extends Ms{constructor(t=1,e=0){let n=(1+Math.sqrt(5))/2,i=[-1,n,0,1,n,0,-1,-n,0,1,-n,0,0,-1,n,0,1,n,0,-1,-n,0,1,-n,n,0,-1,n,0,1,-n,0,-1,-n,0,1],r=[0,11,5,0,5,1,0,1,7,0,7,10,0,10,11,1,5,9,5,11,4,11,10,2,10,7,6,7,1,8,3,9,4,3,4,2,3,2,6,3,6,8,3,8,9,4,9,5,2,4,11,6,2,10,8,6,7,9,8,1];super(i,r,t,e),this.type="IcosahedronGeometry",this.parameters={radius:t,detail:e}}static fromJSON(t){return new s(t.radius,t.detail)}},wa=class s extends Ms{constructor(t=1,e=0){let n=[1,0,0,-1,0,0,0,1,0,0,-1,0,0,0,1,0,0,-1],i=[0,2,4,0,4,3,0,3,5,0,5,2,1,2,5,1,5,3,1,3,4,1,4,2];super(n,i,t,e),this.type="OctahedronGeometry",this.parameters={radius:t,detail:e}}static fromJSON(t){return new s(t.radius,t.detail)}},qi=class s extends $t{constructor(t=.5,e=1,n=32,i=1,r=0,o=Math.PI*2){super(),this.type="RingGeometry",this.parameters={innerRadius:t,outerRadius:e,thetaSegments:n,phiSegments:i,thetaStart:r,thetaLength:o},n=Math.max(3,n),i=Math.max(1,i);let a=[],l=[],c=[],h=[],u=t,d=(e-t)/i,f=new w,m=new nt;for(let x=0;x<=i;x++){for(let g=0;g<=n;g++){let p=r+g/n*o;f.x=u*Math.cos(p),f.y=u*Math.sin(p),l.push(f.x,f.y,f.z),c.push(0,0,1),m.x=(f.x/e+1)/2,m.y=(f.y/e+1)/2,h.push(m.x,m.y)}u+=d}for(let x=0;x<i;x++){let g=x*(n+1);for(let p=0;p<n;p++){let y=p+g,_=y,v=y+n+1,R=y+n+2,E=y+1;a.push(_,v,E),a.push(v,R,E)}}this.setIndex(a),this.setAttribute("position",new kt(l,3)),this.setAttribute("normal",new kt(c,3)),this.setAttribute("uv",new kt(h,2))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new s(t.innerRadius,t.outerRadius,t.thetaSegments,t.phiSegments,t.thetaStart,t.thetaLength)}},Zi=class s extends $t{constructor(t=new Qe([new nt(0,.5),new nt(-.5,-.5),new nt(.5,-.5)]),e=12){super(),this.type="ShapeGeometry",this.parameters={shapes:t,curveSegments:e};let n=[],i=[],r=[],o=[],a=0,l=0;if(Array.isArray(t)===!1)c(t);else for(let h=0;h<t.length;h++)c(t[h]),this.addGroup(a,l,h),a+=l,l=0;this.setIndex(n),this.setAttribute("position",new kt(i,3)),this.setAttribute("normal",new kt(r,3)),this.setAttribute("uv",new kt(o,2));function c(h){let u=i.length/3,d=h.extractPoints(e),f=d.shape,m=d.holes;mi.isClockWise(f)===!1&&(f=f.reverse());for(let g=0,p=m.length;g<p;g++){let y=m[g];mi.isClockWise(y)===!0&&(m[g]=y.reverse())}let x=mi.triangulateShape(f,m);for(let g=0,p=m.length;g<p;g++){let y=m[g];f=f.concat(y)}for(let g=0,p=f.length;g<p;g++){let y=f[g];i.push(y.x,y.y,0),r.push(0,0,1),o.push(y.x,y.y)}for(let g=0,p=x.length;g<p;g++){let y=x[g],_=y[0]+u,v=y[1]+u,R=y[2]+u;n.push(_,v,R),l+=3}}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}toJSON(){let t=super.toJSON(),e=this.parameters.shapes;return Sb(e,t)}static fromJSON(t,e){let n=[];for(let i=0,r=t.shapes.length;i<r;i++){let o=e[t.shapes[i]];n.push(o)}return new s(n,t.curveSegments)}};function Sb(s,t){if(t.shapes=[],Array.isArray(s))for(let e=0,n=s.length;e<n;e++){let i=s[e];t.shapes.push(i.uuid)}else t.shapes.push(s.uuid);return t}var Be=class s extends $t{constructor(t=1,e=32,n=16,i=0,r=Math.PI*2,o=0,a=Math.PI){super(),this.type="SphereGeometry",this.parameters={radius:t,widthSegments:e,heightSegments:n,phiStart:i,phiLength:r,thetaStart:o,thetaLength:a},e=Math.max(3,Math.floor(e)),n=Math.max(2,Math.floor(n));let l=Math.min(o+a,Math.PI),c=0,h=[],u=new w,d=new w,f=[],m=[],x=[],g=[];for(let p=0;p<=n;p++){let y=[],_=p/n,v=0;p===0&&o===0?v=.5/e:p===n&&l===Math.PI&&(v=-.5/e);for(let R=0;R<=e;R++){let E=R/e;u.x=-t*Math.cos(i+E*r)*Math.sin(o+_*a),u.y=t*Math.cos(o+_*a),u.z=t*Math.sin(i+E*r)*Math.sin(o+_*a),m.push(u.x,u.y,u.z),d.copy(u).normalize(),x.push(d.x,d.y,d.z),g.push(E+v,1-_),y.push(c++)}h.push(y)}for(let p=0;p<n;p++)for(let y=0;y<e;y++){let _=h[p][y+1],v=h[p][y],R=h[p+1][y],E=h[p+1][y+1];(p!==0||o>0)&&f.push(_,v,E),(p!==n-1||l<Math.PI)&&f.push(v,R,E)}this.setIndex(f),this.setAttribute("position",new kt(m,3)),this.setAttribute("normal",new kt(x,3)),this.setAttribute("uv",new kt(g,2))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new s(t.radius,t.widthSegments,t.heightSegments,t.phiStart,t.phiLength,t.thetaStart,t.thetaLength)}},Zc=class s extends Ms{constructor(t=1,e=0){let n=[1,1,1,-1,-1,1,-1,1,-1,1,-1,-1],i=[2,1,0,0,3,2,1,3,0,2,3,1];super(n,i,t,e),this.type="TetrahedronGeometry",this.parameters={radius:t,detail:e}}static fromJSON(t){return new s(t.radius,t.detail)}},Dn=class s extends $t{constructor(t=1,e=.4,n=12,i=48,r=Math.PI*2){super(),this.type="TorusGeometry",this.parameters={radius:t,tube:e,radialSegments:n,tubularSegments:i,arc:r},n=Math.floor(n),i=Math.floor(i);let o=[],a=[],l=[],c=[],h=new w,u=new w,d=new w;for(let f=0;f<=n;f++)for(let m=0;m<=i;m++){let x=m/i*r,g=f/n*Math.PI*2;u.x=(t+e*Math.cos(g))*Math.cos(x),u.y=(t+e*Math.cos(g))*Math.sin(x),u.z=e*Math.sin(g),a.push(u.x,u.y,u.z),h.x=t*Math.cos(x),h.y=t*Math.sin(x),d.subVectors(u,h).normalize(),l.push(d.x,d.y,d.z),c.push(m/i),c.push(f/n)}for(let f=1;f<=n;f++)for(let m=1;m<=i;m++){let x=(i+1)*f+m-1,g=(i+1)*(f-1)+m-1,p=(i+1)*(f-1)+m,y=(i+1)*f+m;o.push(x,g,y),o.push(g,p,y)}this.setIndex(o),this.setAttribute("position",new kt(a,3)),this.setAttribute("normal",new kt(l,3)),this.setAttribute("uv",new kt(c,2))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new s(t.radius,t.tube,t.radialSegments,t.tubularSegments,t.arc)}},Jc=class s extends $t{constructor(t=1,e=.4,n=64,i=8,r=2,o=3){super(),this.type="TorusKnotGeometry",this.parameters={radius:t,tube:e,tubularSegments:n,radialSegments:i,p:r,q:o},n=Math.floor(n),i=Math.floor(i);let a=[],l=[],c=[],h=[],u=new w,d=new w,f=new w,m=new w,x=new w,g=new w,p=new w;for(let _=0;_<=n;++_){let v=_/n*r*Math.PI*2;y(v,r,o,t,f),y(v+.01,r,o,t,m),g.subVectors(m,f),p.addVectors(m,f),x.crossVectors(g,p),p.crossVectors(x,g),x.normalize(),p.normalize();for(let R=0;R<=i;++R){let E=R/i*Math.PI*2,A=-e*Math.cos(E),C=e*Math.sin(E);u.x=f.x+(A*p.x+C*x.x),u.y=f.y+(A*p.y+C*x.y),u.z=f.z+(A*p.z+C*x.z),l.push(u.x,u.y,u.z),d.subVectors(u,f).normalize(),c.push(d.x,d.y,d.z),h.push(_/n),h.push(R/i)}}for(let _=1;_<=n;_++)for(let v=1;v<=i;v++){let R=(i+1)*(_-1)+(v-1),E=(i+1)*_+(v-1),A=(i+1)*_+v,C=(i+1)*(_-1)+v;a.push(R,E,C),a.push(E,A,C)}this.setIndex(a),this.setAttribute("position",new kt(l,3)),this.setAttribute("normal",new kt(c,3)),this.setAttribute("uv",new kt(h,2));function y(_,v,R,E,A){let C=Math.cos(_),S=Math.sin(_),M=R/v*_,D=Math.cos(M);A.x=E*(2+D)*.5*C,A.y=E*(2+D)*S*.5,A.z=E*Math.sin(M)*.5}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new s(t.radius,t.tube,t.tubularSegments,t.radialSegments,t.p,t.q)}},Ln=class s extends $t{constructor(t=new oi(new w(-1,-1,0),new w(-1,1,0),new w(1,1,0)),e=64,n=1,i=8,r=!1){super(),this.type="TubeGeometry",this.parameters={path:t,tubularSegments:e,radius:n,radialSegments:i,closed:r};let o=t.computeFrenetFrames(e,r);this.tangents=o.tangents,this.normals=o.normals,this.binormals=o.binormals;let a=new w,l=new w,c=new nt,h=new w,u=[],d=[],f=[],m=[];x(),this.setIndex(m),this.setAttribute("position",new kt(u,3)),this.setAttribute("normal",new kt(d,3)),this.setAttribute("uv",new kt(f,2));function x(){for(let _=0;_<e;_++)g(_);g(r===!1?e:0),y(),p()}function g(_){h=t.getPointAt(_/e,h);let v=o.normals[_],R=o.binormals[_];for(let E=0;E<=i;E++){let A=E/i*Math.PI*2,C=Math.sin(A),S=-Math.cos(A);l.x=S*v.x+C*R.x,l.y=S*v.y+C*R.y,l.z=S*v.z+C*R.z,l.normalize(),d.push(l.x,l.y,l.z),a.x=h.x+n*l.x,a.y=h.y+n*l.y,a.z=h.z+n*l.z,u.push(a.x,a.y,a.z)}}function p(){for(let _=1;_<=e;_++)for(let v=1;v<=i;v++){let R=(i+1)*(_-1)+(v-1),E=(i+1)*_+(v-1),A=(i+1)*_+v,C=(i+1)*(_-1)+v;m.push(R,E,C),m.push(E,A,C)}}function y(){for(let _=0;_<=e;_++)for(let v=0;v<=i;v++)c.x=_/e,c.y=v/i,f.push(c.x,c.y)}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}toJSON(){let t=super.toJSON();return t.path=this.parameters.path.toJSON(),t}static fromJSON(t){return new s(new Wc[t.path.type]().fromJSON(t.path),t.tubularSegments,t.radius,t.radialSegments,t.closed)}},Kc=class extends $t{constructor(t=null){if(super(),this.type="WireframeGeometry",this.parameters={geometry:t},t!==null){let e=[],n=new Set,i=new w,r=new w;if(t.index!==null){let o=t.attributes.position,a=t.index,l=t.groups;l.length===0&&(l=[{start:0,count:a.count,materialIndex:0}]);for(let c=0,h=l.length;c<h;++c){let u=l[c],d=u.start,f=u.count;for(let m=d,x=d+f;m<x;m+=3)for(let g=0;g<3;g++){let p=a.getX(m+g),y=a.getX(m+(g+1)%3);i.fromBufferAttribute(o,p),r.fromBufferAttribute(o,y),u0(i,r,n)===!0&&(e.push(i.x,i.y,i.z),e.push(r.x,r.y,r.z))}}}else{let o=t.attributes.position;for(let a=0,l=o.count/3;a<l;a++)for(let c=0;c<3;c++){let h=3*a+c,u=3*a+(c+1)%3;i.fromBufferAttribute(o,h),r.fromBufferAttribute(o,u),u0(i,r,n)===!0&&(e.push(i.x,i.y,i.z),e.push(r.x,r.y,r.z))}}this.setAttribute("position",new kt(e,3))}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}};function u0(s,t,e){let n=`${s.x},${s.y},${s.z}-${t.x},${t.y},${t.z}`,i=`${t.x},${t.y},${t.z}-${s.x},${s.y},${s.z}`;return e.has(n)===!0||e.has(i)===!0?!1:(e.add(n),e.add(i),!0)}var d0=Object.freeze({__proto__:null,BoxGeometry:Pe,CapsuleGeometry:eo,CircleGeometry:_s,ConeGeometry:ys,CylinderGeometry:Ne,DodecahedronGeometry:Yc,EdgesGeometry:qc,ExtrudeGeometry:yi,IcosahedronGeometry:ar,LatheGeometry:ba,OctahedronGeometry:wa,PlaneGeometry:Xe,PolyhedronGeometry:Ms,RingGeometry:qi,ShapeGeometry:Zi,SphereGeometry:Be,TetrahedronGeometry:Zc,TorusGeometry:Dn,TorusKnotGeometry:Jc,TubeGeometry:Ln,WireframeGeometry:Kc}),jc=class extends ln{static get type(){return"ShadowMaterial"}constructor(t){super(),this.isShadowMaterial=!0,this.color=new Mt(0),this.transparent=!0,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.fog=t.fog,this}},no=class extends Te{static get type(){return"RawShaderMaterial"}constructor(t){super(t),this.isRawShaderMaterial=!0}},we=class extends ln{static get type(){return"MeshStandardMaterial"}constructor(t){super(),this.isMeshStandardMaterial=!0,this.defines={STANDARD:""},this.color=new Mt(16777215),this.roughness=1,this.metalness=0,this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.emissive=new Mt(0),this.emissiveIntensity=1,this.emissiveMap=null,this.bumpMap=null,this.bumpScale=1,this.normalMap=null,this.normalMapType=Ts,this.normalScale=new nt(1,1),this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.roughnessMap=null,this.metalnessMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new kn,this.envMapIntensity=1,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.flatShading=!1,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.defines={STANDARD:""},this.color.copy(t.color),this.roughness=t.roughness,this.metalness=t.metalness,this.map=t.map,this.lightMap=t.lightMap,this.lightMapIntensity=t.lightMapIntensity,this.aoMap=t.aoMap,this.aoMapIntensity=t.aoMapIntensity,this.emissive.copy(t.emissive),this.emissiveMap=t.emissiveMap,this.emissiveIntensity=t.emissiveIntensity,this.bumpMap=t.bumpMap,this.bumpScale=t.bumpScale,this.normalMap=t.normalMap,this.normalMapType=t.normalMapType,this.normalScale.copy(t.normalScale),this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.roughnessMap=t.roughnessMap,this.metalnessMap=t.metalnessMap,this.alphaMap=t.alphaMap,this.envMap=t.envMap,this.envMapRotation.copy(t.envMapRotation),this.envMapIntensity=t.envMapIntensity,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.wireframeLinecap=t.wireframeLinecap,this.wireframeLinejoin=t.wireframeLinejoin,this.flatShading=t.flatShading,this.fog=t.fog,this}},Qc=class extends we{static get type(){return"MeshPhysicalMaterial"}constructor(t){super(),this.isMeshPhysicalMaterial=!0,this.defines={STANDARD:"",PHYSICAL:""},this.anisotropyRotation=0,this.anisotropyMap=null,this.clearcoatMap=null,this.clearcoatRoughness=0,this.clearcoatRoughnessMap=null,this.clearcoatNormalScale=new nt(1,1),this.clearcoatNormalMap=null,this.ior=1.5,Object.defineProperty(this,"reflectivity",{get:function(){return He(2.5*(this.ior-1)/(this.ior+1),0,1)},set:function(e){this.ior=(1+.4*e)/(1-.4*e)}}),this.iridescenceMap=null,this.iridescenceIOR=1.3,this.iridescenceThicknessRange=[100,400],this.iridescenceThicknessMap=null,this.sheenColor=new Mt(0),this.sheenColorMap=null,this.sheenRoughness=1,this.sheenRoughnessMap=null,this.transmissionMap=null,this.thickness=0,this.thicknessMap=null,this.attenuationDistance=1/0,this.attenuationColor=new Mt(1,1,1),this.specularIntensity=1,this.specularIntensityMap=null,this.specularColor=new Mt(1,1,1),this.specularColorMap=null,this._anisotropy=0,this._clearcoat=0,this._dispersion=0,this._iridescence=0,this._sheen=0,this._transmission=0,this.setValues(t)}get anisotropy(){return this._anisotropy}set anisotropy(t){this._anisotropy>0!=t>0&&this.version++,this._anisotropy=t}get clearcoat(){return this._clearcoat}set clearcoat(t){this._clearcoat>0!=t>0&&this.version++,this._clearcoat=t}get iridescence(){return this._iridescence}set iridescence(t){this._iridescence>0!=t>0&&this.version++,this._iridescence=t}get dispersion(){return this._dispersion}set dispersion(t){this._dispersion>0!=t>0&&this.version++,this._dispersion=t}get sheen(){return this._sheen}set sheen(t){this._sheen>0!=t>0&&this.version++,this._sheen=t}get transmission(){return this._transmission}set transmission(t){this._transmission>0!=t>0&&this.version++,this._transmission=t}copy(t){return super.copy(t),this.defines={STANDARD:"",PHYSICAL:""},this.anisotropy=t.anisotropy,this.anisotropyRotation=t.anisotropyRotation,this.anisotropyMap=t.anisotropyMap,this.clearcoat=t.clearcoat,this.clearcoatMap=t.clearcoatMap,this.clearcoatRoughness=t.clearcoatRoughness,this.clearcoatRoughnessMap=t.clearcoatRoughnessMap,this.clearcoatNormalMap=t.clearcoatNormalMap,this.clearcoatNormalScale.copy(t.clearcoatNormalScale),this.dispersion=t.dispersion,this.ior=t.ior,this.iridescence=t.iridescence,this.iridescenceMap=t.iridescenceMap,this.iridescenceIOR=t.iridescenceIOR,this.iridescenceThicknessRange=[...t.iridescenceThicknessRange],this.iridescenceThicknessMap=t.iridescenceThicknessMap,this.sheen=t.sheen,this.sheenColor.copy(t.sheenColor),this.sheenColorMap=t.sheenColorMap,this.sheenRoughness=t.sheenRoughness,this.sheenRoughnessMap=t.sheenRoughnessMap,this.transmission=t.transmission,this.transmissionMap=t.transmissionMap,this.thickness=t.thickness,this.thicknessMap=t.thicknessMap,this.attenuationDistance=t.attenuationDistance,this.attenuationColor.copy(t.attenuationColor),this.specularIntensity=t.specularIntensity,this.specularIntensityMap=t.specularIntensityMap,this.specularColor.copy(t.specularColor),this.specularColorMap=t.specularColorMap,this}},$c=class extends ln{static get type(){return"MeshPhongMaterial"}constructor(t){super(),this.isMeshPhongMaterial=!0,this.color=new Mt(16777215),this.specular=new Mt(1118481),this.shininess=30,this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.emissive=new Mt(0),this.emissiveIntensity=1,this.emissiveMap=null,this.bumpMap=null,this.bumpScale=1,this.normalMap=null,this.normalMapType=Ts,this.normalScale=new nt(1,1),this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.specularMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new kn,this.combine=Fa,this.reflectivity=1,this.refractionRatio=.98,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.flatShading=!1,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.specular.copy(t.specular),this.shininess=t.shininess,this.map=t.map,this.lightMap=t.lightMap,this.lightMapIntensity=t.lightMapIntensity,this.aoMap=t.aoMap,this.aoMapIntensity=t.aoMapIntensity,this.emissive.copy(t.emissive),this.emissiveMap=t.emissiveMap,this.emissiveIntensity=t.emissiveIntensity,this.bumpMap=t.bumpMap,this.bumpScale=t.bumpScale,this.normalMap=t.normalMap,this.normalMapType=t.normalMapType,this.normalScale.copy(t.normalScale),this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.specularMap=t.specularMap,this.alphaMap=t.alphaMap,this.envMap=t.envMap,this.envMapRotation.copy(t.envMapRotation),this.combine=t.combine,this.reflectivity=t.reflectivity,this.refractionRatio=t.refractionRatio,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.wireframeLinecap=t.wireframeLinecap,this.wireframeLinejoin=t.wireframeLinejoin,this.flatShading=t.flatShading,this.fog=t.fog,this}},th=class extends ln{static get type(){return"MeshToonMaterial"}constructor(t){super(),this.isMeshToonMaterial=!0,this.defines={TOON:""},this.color=new Mt(16777215),this.map=null,this.gradientMap=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.emissive=new Mt(0),this.emissiveIntensity=1,this.emissiveMap=null,this.bumpMap=null,this.bumpScale=1,this.normalMap=null,this.normalMapType=Ts,this.normalScale=new nt(1,1),this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.alphaMap=null,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.gradientMap=t.gradientMap,this.lightMap=t.lightMap,this.lightMapIntensity=t.lightMapIntensity,this.aoMap=t.aoMap,this.aoMapIntensity=t.aoMapIntensity,this.emissive.copy(t.emissive),this.emissiveMap=t.emissiveMap,this.emissiveIntensity=t.emissiveIntensity,this.bumpMap=t.bumpMap,this.bumpScale=t.bumpScale,this.normalMap=t.normalMap,this.normalMapType=t.normalMapType,this.normalScale.copy(t.normalScale),this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.alphaMap=t.alphaMap,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.wireframeLinecap=t.wireframeLinecap,this.wireframeLinejoin=t.wireframeLinejoin,this.fog=t.fog,this}},io=class extends ln{static get type(){return"MeshNormalMaterial"}constructor(t){super(),this.isMeshNormalMaterial=!0,this.bumpMap=null,this.bumpScale=1,this.normalMap=null,this.normalMapType=Ts,this.normalScale=new nt(1,1),this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.wireframe=!1,this.wireframeLinewidth=1,this.flatShading=!1,this.setValues(t)}copy(t){return super.copy(t),this.bumpMap=t.bumpMap,this.bumpScale=t.bumpScale,this.normalMap=t.normalMap,this.normalMapType=t.normalMapType,this.normalScale.copy(t.normalScale),this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.flatShading=t.flatShading,this}},eh=class extends ln{static get type(){return"MeshLambertMaterial"}constructor(t){super(),this.isMeshLambertMaterial=!0,this.color=new Mt(16777215),this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.emissive=new Mt(0),this.emissiveIntensity=1,this.emissiveMap=null,this.bumpMap=null,this.bumpScale=1,this.normalMap=null,this.normalMapType=Ts,this.normalScale=new nt(1,1),this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.specularMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new kn,this.combine=Fa,this.reflectivity=1,this.refractionRatio=.98,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.flatShading=!1,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.lightMap=t.lightMap,this.lightMapIntensity=t.lightMapIntensity,this.aoMap=t.aoMap,this.aoMapIntensity=t.aoMapIntensity,this.emissive.copy(t.emissive),this.emissiveMap=t.emissiveMap,this.emissiveIntensity=t.emissiveIntensity,this.bumpMap=t.bumpMap,this.bumpScale=t.bumpScale,this.normalMap=t.normalMap,this.normalMapType=t.normalMapType,this.normalScale.copy(t.normalScale),this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.specularMap=t.specularMap,this.alphaMap=t.alphaMap,this.envMap=t.envMap,this.envMapRotation.copy(t.envMapRotation),this.combine=t.combine,this.reflectivity=t.reflectivity,this.refractionRatio=t.refractionRatio,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.wireframeLinecap=t.wireframeLinecap,this.wireframeLinejoin=t.wireframeLinejoin,this.flatShading=t.flatShading,this.fog=t.fog,this}},nh=class extends ln{static get type(){return"MeshMatcapMaterial"}constructor(t){super(),this.isMeshMatcapMaterial=!0,this.defines={MATCAP:""},this.color=new Mt(16777215),this.matcap=null,this.map=null,this.bumpMap=null,this.bumpScale=1,this.normalMap=null,this.normalMapType=Ts,this.normalScale=new nt(1,1),this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.alphaMap=null,this.flatShading=!1,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.defines={MATCAP:""},this.color.copy(t.color),this.matcap=t.matcap,this.map=t.map,this.bumpMap=t.bumpMap,this.bumpScale=t.bumpScale,this.normalMap=t.normalMap,this.normalMapType=t.normalMapType,this.normalScale.copy(t.normalScale),this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.alphaMap=t.alphaMap,this.flatShading=t.flatShading,this.fog=t.fog,this}},ih=class extends dn{static get type(){return"LineDashedMaterial"}constructor(t){super(),this.isLineDashedMaterial=!0,this.scale=1,this.dashSize=3,this.gapSize=1,this.setValues(t)}copy(t){return super.copy(t),this.scale=t.scale,this.dashSize=t.dashSize,this.gapSize=t.gapSize,this}};function Js(s,t,e){return!s||!e&&s.constructor===t?s:typeof t.BYTES_PER_ELEMENT=="number"?new t(s):Array.prototype.slice.call(s)}function Rm(s){return ArrayBuffer.isView(s)&&!(s instanceof DataView)}function Cm(s){function t(i,r){return s[i]-s[r]}let e=s.length,n=new Array(e);for(let i=0;i!==e;++i)n[i]=i;return n.sort(t),n}function vd(s,t,e){let n=s.length,i=new s.constructor(n);for(let r=0,o=0;o!==n;++r){let a=e[r]*t;for(let l=0;l!==t;++l)i[o++]=s[a+l]}return i}function Af(s,t,e,n){let i=1,r=s[0];for(;r!==void 0&&r[n]===void 0;)r=s[i++];if(r===void 0)return;let o=r[n];if(o!==void 0)if(Array.isArray(o))do o=r[n],o!==void 0&&(t.push(r.time),e.push.apply(e,o)),r=s[i++];while(r!==void 0);else if(o.toArray!==void 0)do o=r[n],o!==void 0&&(t.push(r.time),o.toArray(e,e.length)),r=s[i++];while(r!==void 0);else do o=r[n],o!==void 0&&(t.push(r.time),e.push(o)),r=s[i++];while(r!==void 0)}function Eb(s,t,e,n,i=30){let r=s.clone();r.name=t;let o=[];for(let l=0;l<r.tracks.length;++l){let c=r.tracks[l],h=c.getValueSize(),u=[],d=[];for(let f=0;f<c.times.length;++f){let m=c.times[f]*i;if(!(m<e||m>=n)){u.push(c.times[f]);for(let x=0;x<h;++x)d.push(c.values[f*h+x])}}u.length!==0&&(c.times=Js(u,c.times.constructor),c.values=Js(d,c.values.constructor),o.push(c))}r.tracks=o;let a=1/0;for(let l=0;l<r.tracks.length;++l)a>r.tracks[l].times[0]&&(a=r.tracks[l].times[0]);for(let l=0;l<r.tracks.length;++l)r.tracks[l].shift(-1*a);return r.resetDuration(),r}function Tb(s,t=0,e=s,n=30){n<=0&&(n=30);let i=e.tracks.length,r=t/n;for(let o=0;o<i;++o){let a=e.tracks[o],l=a.ValueTypeName;if(l==="bool"||l==="string")continue;let c=s.tracks.find(function(p){return p.name===a.name&&p.ValueTypeName===l});if(c===void 0)continue;let h=0,u=a.getValueSize();a.createInterpolant.isInterpolantFactoryMethodGLTFCubicSpline&&(h=u/3);let d=0,f=c.getValueSize();c.createInterpolant.isInterpolantFactoryMethodGLTFCubicSpline&&(d=f/3);let m=a.times.length-1,x;if(r<=a.times[0]){let p=h,y=u-h;x=a.values.slice(p,y)}else if(r>=a.times[m]){let p=m*u+h,y=p+u-h;x=a.values.slice(p,y)}else{let p=a.createInterpolant(),y=h,_=u-h;p.evaluate(r),x=p.resultBuffer.slice(y,_)}l==="quaternion"&&new en().fromArray(x).normalize().conjugate().toArray(x);let g=c.times.length;for(let p=0;p<g;++p){let y=p*f+d;if(l==="quaternion")en.multiplyQuaternionsFlat(c.values,y,x,0,c.values,y);else{let _=f-d*2;for(let v=0;v<_;++v)c.values[y+v]-=x[v]}}}return s.blendMode=Mf,s}var wb={convertArray:Js,isTypedArray:Rm,getKeyframeOrder:Cm,sortedArray:vd,flattenJSON:Af,subclip:Eb,makeClipAdditive:Tb},lr=class{constructor(t,e,n,i){this.parameterPositions=t,this._cachedIndex=0,this.resultBuffer=i!==void 0?i:new e.constructor(n),this.sampleValues=e,this.valueSize=n,this.settings=null,this.DefaultSettings_={}}evaluate(t){let e=this.parameterPositions,n=this._cachedIndex,i=e[n],r=e[n-1];t:{e:{let o;n:{i:if(!(t<i)){for(let a=n+2;;){if(i===void 0){if(t<r)break i;return n=e.length,this._cachedIndex=n,this.copySampleValue_(n-1)}if(n===a)break;if(r=i,i=e[++n],t<i)break e}o=e.length;break n}if(!(t>=r)){let a=e[1];t<a&&(n=2,r=a);for(let l=n-2;;){if(r===void 0)return this._cachedIndex=0,this.copySampleValue_(0);if(n===l)break;if(i=r,r=e[--n-1],t>=r)break e}o=n,n=0;break n}break t}for(;n<o;){let a=n+o>>>1;t<e[a]?o=a:n=a+1}if(i=e[n],r=e[n-1],r===void 0)return this._cachedIndex=0,this.copySampleValue_(0);if(i===void 0)return n=e.length,this._cachedIndex=n,this.copySampleValue_(n-1)}this._cachedIndex=n,this.intervalChanged_(n,r,i)}return this.interpolate_(n,r,t,i)}getSettings_(){return this.settings||this.DefaultSettings_}copySampleValue_(t){let e=this.resultBuffer,n=this.sampleValues,i=this.valueSize,r=t*i;for(let o=0;o!==i;++o)e[o]=n[r+o];return e}interpolate_(){throw new Error("call to abstract method")}intervalChanged_(){}},sh=class extends lr{constructor(t,e,n,i){super(t,e,n,i),this._weightPrev=-0,this._offsetPrev=-0,this._weightNext=-0,this._offsetNext=-0,this.DefaultSettings_={endingStart:qs,endingEnd:qs}}intervalChanged_(t,e,n){let i=this.parameterPositions,r=t-2,o=t+1,a=i[r],l=i[o];if(a===void 0)switch(this.getSettings_().endingStart){case Zs:r=t,a=2*e-n;break;case ra:r=i.length-2,a=e+i[r]-i[r+1];break;default:r=t,a=n}if(l===void 0)switch(this.getSettings_().endingEnd){case Zs:o=t,l=2*n-e;break;case ra:o=1,l=n+i[1]-i[0];break;default:o=t-1,l=e}let c=(n-e)*.5,h=this.valueSize;this._weightPrev=c/(e-a),this._weightNext=c/(l-n),this._offsetPrev=r*h,this._offsetNext=o*h}interpolate_(t,e,n,i){let r=this.resultBuffer,o=this.sampleValues,a=this.valueSize,l=t*a,c=l-a,h=this._offsetPrev,u=this._offsetNext,d=this._weightPrev,f=this._weightNext,m=(n-e)/(i-e),x=m*m,g=x*m,p=-d*g+2*d*x-d*m,y=(1+d)*g+(-1.5-2*d)*x+(-.5+d)*m+1,_=(-1-f)*g+(1.5+f)*x+.5*m,v=f*g-f*x;for(let R=0;R!==a;++R)r[R]=p*o[h+R]+y*o[c+R]+_*o[l+R]+v*o[u+R];return r}},Aa=class extends lr{constructor(t,e,n,i){super(t,e,n,i)}interpolate_(t,e,n,i){let r=this.resultBuffer,o=this.sampleValues,a=this.valueSize,l=t*a,c=l-a,h=(n-e)/(i-e),u=1-h;for(let d=0;d!==a;++d)r[d]=o[c+d]*u+o[l+d]*h;return r}},rh=class extends lr{constructor(t,e,n,i){super(t,e,n,i)}interpolate_(t){return this.copySampleValue_(t-1)}},Vn=class{constructor(t,e,n,i){if(t===void 0)throw new Error("THREE.KeyframeTrack: track name is undefined");if(e===void 0||e.length===0)throw new Error("THREE.KeyframeTrack: no keyframes in track named "+t);this.name=t,this.times=Js(e,this.TimeBufferType),this.values=Js(n,this.ValueBufferType),this.setInterpolation(i||this.DefaultInterpolation)}static toJSON(t){let e=t.constructor,n;if(e.toJSON!==this.toJSON)n=e.toJSON(t);else{n={name:t.name,times:Js(t.times,Array),values:Js(t.values,Array)};let i=t.getInterpolation();i!==t.DefaultInterpolation&&(n.interpolation=i)}return n.type=t.ValueTypeName,n}InterpolantFactoryMethodDiscrete(t){return new rh(this.times,this.values,this.getValueSize(),t)}InterpolantFactoryMethodLinear(t){return new Aa(this.times,this.values,this.getValueSize(),t)}InterpolantFactoryMethodSmooth(t){return new sh(this.times,this.values,this.getValueSize(),t)}setInterpolation(t){let e;switch(t){case sa:e=this.InterpolantFactoryMethodDiscrete;break;case Sc:e=this.InterpolantFactoryMethodLinear;break;case Vl:e=this.InterpolantFactoryMethodSmooth;break}if(e===void 0){let n="unsupported interpolation for "+this.ValueTypeName+" keyframe track named "+this.name;if(this.createInterpolant===void 0)if(t!==this.DefaultInterpolation)this.setInterpolation(this.DefaultInterpolation);else throw new Error(n);return console.warn("THREE.KeyframeTrack:",n),this}return this.createInterpolant=e,this}getInterpolation(){switch(this.createInterpolant){case this.InterpolantFactoryMethodDiscrete:return sa;case this.InterpolantFactoryMethodLinear:return Sc;case this.InterpolantFactoryMethodSmooth:return Vl}}getValueSize(){return this.values.length/this.times.length}shift(t){if(t!==0){let e=this.times;for(let n=0,i=e.length;n!==i;++n)e[n]+=t}return this}scale(t){if(t!==1){let e=this.times;for(let n=0,i=e.length;n!==i;++n)e[n]*=t}return this}trim(t,e){let n=this.times,i=n.length,r=0,o=i-1;for(;r!==i&&n[r]<t;)++r;for(;o!==-1&&n[o]>e;)--o;if(++o,r!==0||o!==i){r>=o&&(o=Math.max(o,1),r=o-1);let a=this.getValueSize();this.times=n.slice(r,o),this.values=this.values.slice(r*a,o*a)}return this}validate(){let t=!0,e=this.getValueSize();e-Math.floor(e)!==0&&(console.error("THREE.KeyframeTrack: Invalid value size in track.",this),t=!1);let n=this.times,i=this.values,r=n.length;r===0&&(console.error("THREE.KeyframeTrack: Track is empty.",this),t=!1);let o=null;for(let a=0;a!==r;a++){let l=n[a];if(typeof l=="number"&&isNaN(l)){console.error("THREE.KeyframeTrack: Time is not a valid number.",this,a,l),t=!1;break}if(o!==null&&o>l){console.error("THREE.KeyframeTrack: Out of order keys.",this,a,l,o),t=!1;break}o=l}if(i!==void 0&&Rm(i))for(let a=0,l=i.length;a!==l;++a){let c=i[a];if(isNaN(c)){console.error("THREE.KeyframeTrack: Value is not a valid number.",this,a,c),t=!1;break}}return t}optimize(){let t=this.times.slice(),e=this.values.slice(),n=this.getValueSize(),i=this.getInterpolation()===Vl,r=t.length-1,o=1;for(let a=1;a<r;++a){let l=!1,c=t[a],h=t[a+1];if(c!==h&&(a!==1||c!==t[0]))if(i)l=!0;else{let u=a*n,d=u-n,f=u+n;for(let m=0;m!==n;++m){let x=e[u+m];if(x!==e[d+m]||x!==e[f+m]){l=!0;break}}}if(l){if(a!==o){t[o]=t[a];let u=a*n,d=o*n;for(let f=0;f!==n;++f)e[d+f]=e[u+f]}++o}}if(r>0){t[o]=t[r];for(let a=r*n,l=o*n,c=0;c!==n;++c)e[l+c]=e[a+c];++o}return o!==t.length?(this.times=t.slice(0,o),this.values=e.slice(0,o*n)):(this.times=t,this.values=e),this}clone(){let t=this.times.slice(),e=this.values.slice(),n=this.constructor,i=new n(this.name,t,e);return i.createInterpolant=this.createInterpolant,i}};Vn.prototype.TimeBufferType=Float32Array;Vn.prototype.ValueBufferType=Float32Array;Vn.prototype.DefaultInterpolation=Sc;var Ji=class extends Vn{constructor(t,e,n){super(t,e,n)}};Ji.prototype.ValueTypeName="bool";Ji.prototype.ValueBufferType=Array;Ji.prototype.DefaultInterpolation=sa;Ji.prototype.InterpolantFactoryMethodLinear=void 0;Ji.prototype.InterpolantFactoryMethodSmooth=void 0;var Ra=class extends Vn{};Ra.prototype.ValueTypeName="color";var cr=class extends Vn{};cr.prototype.ValueTypeName="number";var oh=class extends lr{constructor(t,e,n,i){super(t,e,n,i)}interpolate_(t,e,n,i){let r=this.resultBuffer,o=this.sampleValues,a=this.valueSize,l=(n-e)/(i-e),c=t*a;for(let h=c+a;c!==h;c+=4)en.slerpFlat(r,0,o,c-a,o,c,l);return r}},hr=class extends Vn{InterpolantFactoryMethodLinear(t){return new oh(this.times,this.values,this.getValueSize(),t)}};hr.prototype.ValueTypeName="quaternion";hr.prototype.InterpolantFactoryMethodSmooth=void 0;var Ki=class extends Vn{constructor(t,e,n){super(t,e,n)}};Ki.prototype.ValueTypeName="string";Ki.prototype.ValueBufferType=Array;Ki.prototype.DefaultInterpolation=sa;Ki.prototype.InterpolantFactoryMethodLinear=void 0;Ki.prototype.InterpolantFactoryMethodSmooth=void 0;var ur=class extends Vn{};ur.prototype.ValueTypeName="vector";var dr=class{constructor(t="",e=-1,n=[],i=Ih){this.name=t,this.tracks=n,this.duration=e,this.blendMode=i,this.uuid=zn(),this.duration<0&&this.resetDuration()}static parse(t){let e=[],n=t.tracks,i=1/(t.fps||1);for(let o=0,a=n.length;o!==a;++o)e.push(Rb(n[o]).scale(i));let r=new this(t.name,t.duration,e,t.blendMode);return r.uuid=t.uuid,r}static toJSON(t){let e=[],n=t.tracks,i={name:t.name,duration:t.duration,tracks:e,uuid:t.uuid,blendMode:t.blendMode};for(let r=0,o=n.length;r!==o;++r)e.push(Vn.toJSON(n[r]));return i}static CreateFromMorphTargetSequence(t,e,n,i){let r=e.length,o=[];for(let a=0;a<r;a++){let l=[],c=[];l.push((a+r-1)%r,a,(a+1)%r),c.push(0,1,0);let h=Cm(l);l=vd(l,1,h),c=vd(c,1,h),!i&&l[0]===0&&(l.push(r),c.push(c[0])),o.push(new cr(".morphTargetInfluences["+e[a].name+"]",l,c).scale(1/n))}return new this(t,-1,o)}static findByName(t,e){let n=t;if(!Array.isArray(t)){let i=t;n=i.geometry&&i.geometry.animations||i.animations}for(let i=0;i<n.length;i++)if(n[i].name===e)return n[i];return null}static CreateClipsFromMorphTargetSequences(t,e,n){let i={},r=/^([\w-]*?)([\d]+)$/;for(let a=0,l=t.length;a<l;a++){let c=t[a],h=c.name.match(r);if(h&&h.length>1){let u=h[1],d=i[u];d||(i[u]=d=[]),d.push(c)}}let o=[];for(let a in i)o.push(this.CreateFromMorphTargetSequence(a,i[a],e,n));return o}static parseAnimation(t,e){if(!t)return console.error("THREE.AnimationClip: No animation in JSONLoader data."),null;let n=function(u,d,f,m,x){if(f.length!==0){let g=[],p=[];Af(f,g,p,m),g.length!==0&&x.push(new u(d,g,p))}},i=[],r=t.name||"default",o=t.fps||30,a=t.blendMode,l=t.length||-1,c=t.hierarchy||[];for(let u=0;u<c.length;u++){let d=c[u].keys;if(!(!d||d.length===0))if(d[0].morphTargets){let f={},m;for(m=0;m<d.length;m++)if(d[m].morphTargets)for(let x=0;x<d[m].morphTargets.length;x++)f[d[m].morphTargets[x]]=-1;for(let x in f){let g=[],p=[];for(let y=0;y!==d[m].morphTargets.length;++y){let _=d[m];g.push(_.time),p.push(_.morphTarget===x?1:0)}i.push(new cr(".morphTargetInfluence["+x+"]",g,p))}l=f.length*o}else{let f=".bones["+e[u].name+"]";n(ur,f+".position",d,"pos",i),n(hr,f+".quaternion",d,"rot",i),n(ur,f+".scale",d,"scl",i)}}return i.length===0?null:new this(r,l,i,a)}resetDuration(){let t=this.tracks,e=0;for(let n=0,i=t.length;n!==i;++n){let r=this.tracks[n];e=Math.max(e,r.times[r.times.length-1])}return this.duration=e,this}trim(){for(let t=0;t<this.tracks.length;t++)this.tracks[t].trim(0,this.duration);return this}validate(){let t=!0;for(let e=0;e<this.tracks.length;e++)t=t&&this.tracks[e].validate();return t}optimize(){for(let t=0;t<this.tracks.length;t++)this.tracks[t].optimize();return this}clone(){let t=[];for(let e=0;e<this.tracks.length;e++)t.push(this.tracks[e].clone());return new this.constructor(this.name,this.duration,t,this.blendMode)}toJSON(){return this.constructor.toJSON(this)}};function Ab(s){switch(s.toLowerCase()){case"scalar":case"double":case"float":case"number":case"integer":return cr;case"vector":case"vector2":case"vector3":case"vector4":return ur;case"color":return Ra;case"quaternion":return hr;case"bool":case"boolean":return Ji;case"string":return Ki}throw new Error("THREE.KeyframeTrack: Unsupported typeName: "+s)}function Rb(s){if(s.type===void 0)throw new Error("THREE.KeyframeTrack: track type undefined, can not parse");let t=Ab(s.type);if(s.times===void 0){let e=[],n=[];Af(s.keys,e,n,"value"),s.times=e,s.values=n}return t.parse!==void 0?t.parse(s):new t(s.name,s.times,s.values,s.interpolation)}var zi={enabled:!1,files:{},add:function(s,t){this.enabled!==!1&&(this.files[s]=t)},get:function(s){if(this.enabled!==!1)return this.files[s]},remove:function(s){delete this.files[s]},clear:function(){this.files={}}},Ca=class{constructor(t,e,n){let i=this,r=!1,o=0,a=0,l,c=[];this.onStart=void 0,this.onLoad=t,this.onProgress=e,this.onError=n,this.itemStart=function(h){a++,r===!1&&i.onStart!==void 0&&i.onStart(h,o,a),r=!0},this.itemEnd=function(h){o++,i.onProgress!==void 0&&i.onProgress(h,o,a),o===a&&(r=!1,i.onLoad!==void 0&&i.onLoad())},this.itemError=function(h){i.onError!==void 0&&i.onError(h)},this.resolveURL=function(h){return l?l(h):h},this.setURLModifier=function(h){return l=h,this},this.addHandler=function(h,u){return c.push(h,u),this},this.removeHandler=function(h){let u=c.indexOf(h);return u!==-1&&c.splice(u,2),this},this.getHandler=function(h){for(let u=0,d=c.length;u<d;u+=2){let f=c[u],m=c[u+1];if(f.global&&(f.lastIndex=0),f.test(h))return m}return null}}},Pm=new Ca,_n=class{constructor(t){this.manager=t!==void 0?t:Pm,this.crossOrigin="anonymous",this.withCredentials=!1,this.path="",this.resourcePath="",this.requestHeader={}}load(){}loadAsync(t,e){let n=this;return new Promise(function(i,r){n.load(t,i,e,r)})}parse(){}setCrossOrigin(t){return this.crossOrigin=t,this}setWithCredentials(t){return this.withCredentials=t,this}setPath(t){return this.path=t,this}setResourcePath(t){return this.resourcePath=t,this}setRequestHeader(t){return this.requestHeader=t,this}};_n.DEFAULT_MATERIAL_NAME="__DEFAULT";var Ni={},_d=class extends Error{constructor(t,e){super(t),this.response=e}},ai=class extends _n{constructor(t){super(t)}load(t,e,n,i){t===void 0&&(t=""),this.path!==void 0&&(t=this.path+t),t=this.manager.resolveURL(t);let r=zi.get(t);if(r!==void 0)return this.manager.itemStart(t),setTimeout(()=>{e&&e(r),this.manager.itemEnd(t)},0),r;if(Ni[t]!==void 0){Ni[t].push({onLoad:e,onProgress:n,onError:i});return}Ni[t]=[],Ni[t].push({onLoad:e,onProgress:n,onError:i});let o=new Request(t,{headers:new Headers(this.requestHeader),credentials:this.withCredentials?"include":"same-origin"}),a=this.mimeType,l=this.responseType;fetch(o).then(c=>{if(c.status===200||c.status===0){if(c.status===0&&console.warn("THREE.FileLoader: HTTP Status 0 received."),typeof ReadableStream>"u"||c.body===void 0||c.body.getReader===void 0)return c;let h=Ni[t],u=c.body.getReader(),d=c.headers.get("X-File-Size")||c.headers.get("Content-Length"),f=d?parseInt(d):0,m=f!==0,x=0,g=new ReadableStream({start(p){y();function y(){u.read().then(({done:_,value:v})=>{if(_)p.close();else{x+=v.byteLength;let R=new ProgressEvent("progress",{lengthComputable:m,loaded:x,total:f});for(let E=0,A=h.length;E<A;E++){let C=h[E];C.onProgress&&C.onProgress(R)}p.enqueue(v),y()}},_=>{p.error(_)})}}});return new Response(g)}else throw new _d(`fetch for "${c.url}" responded with ${c.status}: ${c.statusText}`,c)}).then(c=>{switch(l){case"arraybuffer":return c.arrayBuffer();case"blob":return c.blob();case"document":return c.text().then(h=>new DOMParser().parseFromString(h,a));case"json":return c.json();default:if(a===void 0)return c.text();{let u=/charset="?([^;"\s]*)"?/i.exec(a),d=u&&u[1]?u[1].toLowerCase():void 0,f=new TextDecoder(d);return c.arrayBuffer().then(m=>f.decode(m))}}}).then(c=>{zi.add(t,c);let h=Ni[t];delete Ni[t];for(let u=0,d=h.length;u<d;u++){let f=h[u];f.onLoad&&f.onLoad(c)}}).catch(c=>{let h=Ni[t];if(h===void 0)throw this.manager.itemError(t),c;delete Ni[t];for(let u=0,d=h.length;u<d;u++){let f=h[u];f.onError&&f.onError(c)}this.manager.itemError(t)}).finally(()=>{this.manager.itemEnd(t)}),this.manager.itemStart(t)}setResponseType(t){return this.responseType=t,this}setMimeType(t){return this.mimeType=t,this}},yd=class extends _n{constructor(t){super(t)}load(t,e,n,i){let r=this,o=new ai(this.manager);o.setPath(this.path),o.setRequestHeader(this.requestHeader),o.setWithCredentials(this.withCredentials),o.load(t,function(a){try{e(r.parse(JSON.parse(a)))}catch(l){i?i(l):console.error(l),r.manager.itemError(t)}},n,i)}parse(t){let e=[];for(let n=0;n<t.length;n++){let i=dr.parse(t[n]);e.push(i)}return e}},Md=class extends _n{constructor(t){super(t)}load(t,e,n,i){let r=this,o=[],a=new $r,l=new ai(this.manager);l.setPath(this.path),l.setResponseType("arraybuffer"),l.setRequestHeader(this.requestHeader),l.setWithCredentials(r.withCredentials);let c=0;function h(u){l.load(t[u],function(d){let f=r.parse(d,!0);o[u]={width:f.width,height:f.height,format:f.format,mipmaps:f.mipmaps},c+=1,c===6&&(f.mipmapCount===1&&(a.minFilter=Ve),a.image=o,a.format=f.format,a.needsUpdate=!0,e&&e(a))},n,i)}if(Array.isArray(t))for(let u=0,d=t.length;u<d;++u)h(u);else l.load(t,function(u){let d=r.parse(u,!0);if(d.isCubemap){let f=d.mipmaps.length/d.mipmapCount;for(let m=0;m<f;m++){o[m]={mipmaps:[]};for(let x=0;x<d.mipmapCount;x++)o[m].mipmaps.push(d.mipmaps[m*d.mipmapCount+x]),o[m].format=d.format,o[m].width=d.width,o[m].height=d.height}a.image=o}else a.image.width=d.width,a.image.height=d.height,a.mipmaps=d.mipmaps;d.mipmapCount===1&&(a.minFilter=Ve),a.format=d.format,a.needsUpdate=!0,e&&e(a)},n,i);return a}},fr=class extends _n{constructor(t){super(t)}load(t,e,n,i){this.path!==void 0&&(t=this.path+t),t=this.manager.resolveURL(t);let r=this,o=zi.get(t);if(o!==void 0)return r.manager.itemStart(t),setTimeout(function(){e&&e(o),r.manager.itemEnd(t)},0),o;let a=la("img");function l(){h(),zi.add(t,this),e&&e(this),r.manager.itemEnd(t)}function c(u){h(),i&&i(u),r.manager.itemError(t),r.manager.itemEnd(t)}function h(){a.removeEventListener("load",l,!1),a.removeEventListener("error",c,!1)}return a.addEventListener("load",l,!1),a.addEventListener("error",c,!1),t.slice(0,5)!=="data:"&&this.crossOrigin!==void 0&&(a.crossOrigin=this.crossOrigin),r.manager.itemStart(t),a.src=t,a}},bd=class extends _n{constructor(t){super(t)}load(t,e,n,i){let r=new tr;r.colorSpace=ke;let o=new fr(this.manager);o.setCrossOrigin(this.crossOrigin),o.setPath(this.path);let a=0;function l(c){o.load(t[c],function(h){r.images[c]=h,a++,a===6&&(r.needsUpdate=!0,e&&e(r))},void 0,i)}for(let c=0;c<t.length;++c)l(c);return r}},Sd=class extends _n{constructor(t){super(t)}load(t,e,n,i){let r=this,o=new vn,a=new ai(this.manager);return a.setResponseType("arraybuffer"),a.setRequestHeader(this.requestHeader),a.setPath(this.path),a.setWithCredentials(r.withCredentials),a.load(t,function(l){let c;try{c=r.parse(l)}catch(h){if(i!==void 0)i(h);else{console.error(h);return}}c.image!==void 0?o.image=c.image:c.data!==void 0&&(o.image.width=c.width,o.image.height=c.height,o.image.data=c.data),o.wrapS=c.wrapS!==void 0?c.wrapS:qn,o.wrapT=c.wrapT!==void 0?c.wrapT:qn,o.magFilter=c.magFilter!==void 0?c.magFilter:Ve,o.minFilter=c.minFilter!==void 0?c.minFilter:Ve,o.anisotropy=c.anisotropy!==void 0?c.anisotropy:1,c.colorSpace!==void 0&&(o.colorSpace=c.colorSpace),c.flipY!==void 0&&(o.flipY=c.flipY),c.format!==void 0&&(o.format=c.format),c.type!==void 0&&(o.type=c.type),c.mipmaps!==void 0&&(o.mipmaps=c.mipmaps,o.minFilter=fi),c.mipmapCount===1&&(o.minFilter=Ve),c.generateMipmaps!==void 0&&(o.generateMipmaps=c.generateMipmaps),o.needsUpdate=!0,e&&e(o,c)},n,i),o}},Ed=class extends _n{constructor(t){super(t)}load(t,e,n,i){let r=new $e,o=new fr(this.manager);return o.setCrossOrigin(this.crossOrigin),o.setPath(this.path),o.load(t,function(a){r.image=a,r.needsUpdate=!0,e!==void 0&&e(r)},n,i),r}},Mi=class extends ye{constructor(t,e=1){super(),this.isLight=!0,this.type="Light",this.color=new Mt(t),this.intensity=e}dispose(){}copy(t,e){return super.copy(t,e),this.color.copy(t.color),this.intensity=t.intensity,this}toJSON(t){let e=super.toJSON(t);return e.object.color=this.color.getHex(),e.object.intensity=this.intensity,this.groundColor!==void 0&&(e.object.groundColor=this.groundColor.getHex()),this.distance!==void 0&&(e.object.distance=this.distance),this.angle!==void 0&&(e.object.angle=this.angle),this.decay!==void 0&&(e.object.decay=this.decay),this.penumbra!==void 0&&(e.object.penumbra=this.penumbra),this.shadow!==void 0&&(e.object.shadow=this.shadow.toJSON()),this.target!==void 0&&(e.object.target=this.target.uuid),e}},so=class extends Mi{constructor(t,e,n){super(t,n),this.isHemisphereLight=!0,this.type="HemisphereLight",this.position.copy(ye.DEFAULT_UP),this.updateMatrix(),this.groundColor=new Mt(e)}copy(t,e){return super.copy(t,e),this.groundColor.copy(t.groundColor),this}},Fu=new Xt,f0=new w,p0=new w,Pa=class{constructor(t){this.camera=t,this.intensity=1,this.bias=0,this.normalBias=0,this.radius=1,this.blurSamples=8,this.mapSize=new nt(512,512),this.map=null,this.mapPass=null,this.matrix=new Xt,this.autoUpdate=!0,this.needsUpdate=!1,this._frustum=new er,this._frameExtents=new nt(1,1),this._viewportCount=1,this._viewports=[new me(0,0,1,1)]}getViewportCount(){return this._viewportCount}getFrustum(){return this._frustum}updateMatrices(t){let e=this.camera,n=this.matrix;f0.setFromMatrixPosition(t.matrixWorld),e.position.copy(f0),p0.setFromMatrixPosition(t.target.matrixWorld),e.lookAt(p0),e.updateMatrixWorld(),Fu.multiplyMatrices(e.projectionMatrix,e.matrixWorldInverse),this._frustum.setFromProjectionMatrix(Fu),n.set(.5,0,0,.5,0,.5,0,.5,0,0,.5,.5,0,0,0,1),n.multiply(Fu)}getViewport(t){return this._viewports[t]}getFrameExtents(){return this._frameExtents}dispose(){this.map&&this.map.dispose(),this.mapPass&&this.mapPass.dispose()}copy(t){return this.camera=t.camera.clone(),this.intensity=t.intensity,this.bias=t.bias,this.radius=t.radius,this.mapSize.copy(t.mapSize),this}clone(){return new this.constructor().copy(this)}toJSON(){let t={};return this.intensity!==1&&(t.intensity=this.intensity),this.bias!==0&&(t.bias=this.bias),this.normalBias!==0&&(t.normalBias=this.normalBias),this.radius!==1&&(t.radius=this.radius),(this.mapSize.x!==512||this.mapSize.y!==512)&&(t.mapSize=this.mapSize.toArray()),t.camera=this.camera.toJSON(!1).object,delete t.camera.matrix,t}},Td=class extends Pa{constructor(){super(new We(50,1,.5,500)),this.isSpotLightShadow=!0,this.focus=1}updateMatrices(t){let e=this.camera,n=Zr*2*t.angle*this.focus,i=this.mapSize.width/this.mapSize.height,r=t.distance||e.far;(n!==e.fov||i!==e.aspect||r!==e.far)&&(e.fov=n,e.aspect=i,e.far=r,e.updateProjectionMatrix()),super.updateMatrices(t)}copy(t){return super.copy(t),this.focus=t.focus,this}},ah=class extends Mi{constructor(t,e,n=0,i=Math.PI/3,r=0,o=2){super(t,e),this.isSpotLight=!0,this.type="SpotLight",this.position.copy(ye.DEFAULT_UP),this.updateMatrix(),this.target=new ye,this.distance=n,this.angle=i,this.penumbra=r,this.decay=o,this.map=null,this.shadow=new Td}get power(){return this.intensity*Math.PI}set power(t){this.intensity=t/Math.PI}dispose(){this.shadow.dispose()}copy(t,e){return super.copy(t,e),this.distance=t.distance,this.angle=t.angle,this.penumbra=t.penumbra,this.decay=t.decay,this.target=t.target.clone(),this.shadow=t.shadow.clone(),this}},m0=new Xt,ko=new w,Bu=new w,wd=class extends Pa{constructor(){super(new We(90,1,.5,500)),this.isPointLightShadow=!0,this._frameExtents=new nt(4,2),this._viewportCount=6,this._viewports=[new me(2,1,1,1),new me(0,1,1,1),new me(3,1,1,1),new me(1,1,1,1),new me(3,0,1,1),new me(1,0,1,1)],this._cubeDirections=[new w(1,0,0),new w(-1,0,0),new w(0,0,1),new w(0,0,-1),new w(0,1,0),new w(0,-1,0)],this._cubeUps=[new w(0,1,0),new w(0,1,0),new w(0,1,0),new w(0,1,0),new w(0,0,1),new w(0,0,-1)]}updateMatrices(t,e=0){let n=this.camera,i=this.matrix,r=t.distance||n.far;r!==n.far&&(n.far=r,n.updateProjectionMatrix()),ko.setFromMatrixPosition(t.matrixWorld),n.position.copy(ko),Bu.copy(n.position),Bu.add(this._cubeDirections[e]),n.up.copy(this._cubeUps[e]),n.lookAt(Bu),n.updateMatrixWorld(),i.makeTranslation(-ko.x,-ko.y,-ko.z),m0.multiplyMatrices(n.projectionMatrix,n.matrixWorldInverse),this._frustum.setFromProjectionMatrix(m0)}},ro=class extends Mi{constructor(t,e,n=0,i=2){super(t,e),this.isPointLight=!0,this.type="PointLight",this.distance=n,this.decay=i,this.shadow=new wd}get power(){return this.intensity*4*Math.PI}set power(t){this.intensity=t/(4*Math.PI)}dispose(){this.shadow.dispose()}copy(t,e){return super.copy(t,e),this.distance=t.distance,this.decay=t.decay,this.shadow=t.shadow.clone(),this}},Ad=class extends Pa{constructor(){super(new xi(-5,5,5,-5,.5,500)),this.isDirectionalLightShadow=!0}},pr=class extends Mi{constructor(t,e){super(t,e),this.isDirectionalLight=!0,this.type="DirectionalLight",this.position.copy(ye.DEFAULT_UP),this.updateMatrix(),this.target=new ye,this.shadow=new Ad}dispose(){this.shadow.dispose()}copy(t){return super.copy(t),this.target=t.target.clone(),this.shadow=t.shadow.clone(),this}},lh=class extends Mi{constructor(t,e){super(t,e),this.isAmbientLight=!0,this.type="AmbientLight"}},ch=class extends Mi{constructor(t,e,n=10,i=10){super(t,e),this.isRectAreaLight=!0,this.type="RectAreaLight",this.width=n,this.height=i}get power(){return this.intensity*this.width*this.height*Math.PI}set power(t){this.intensity=t/(this.width*this.height*Math.PI)}copy(t){return super.copy(t),this.width=t.width,this.height=t.height,this}toJSON(t){let e=super.toJSON(t);return e.object.width=this.width,e.object.height=this.height,e}},hh=class{constructor(){this.isSphericalHarmonics3=!0,this.coefficients=[];for(let t=0;t<9;t++)this.coefficients.push(new w)}set(t){for(let e=0;e<9;e++)this.coefficients[e].copy(t[e]);return this}zero(){for(let t=0;t<9;t++)this.coefficients[t].set(0,0,0);return this}getAt(t,e){let n=t.x,i=t.y,r=t.z,o=this.coefficients;return e.copy(o[0]).multiplyScalar(.282095),e.addScaledVector(o[1],.488603*i),e.addScaledVector(o[2],.488603*r),e.addScaledVector(o[3],.488603*n),e.addScaledVector(o[4],1.092548*(n*i)),e.addScaledVector(o[5],1.092548*(i*r)),e.addScaledVector(o[6],.315392*(3*r*r-1)),e.addScaledVector(o[7],1.092548*(n*r)),e.addScaledVector(o[8],.546274*(n*n-i*i)),e}getIrradianceAt(t,e){let n=t.x,i=t.y,r=t.z,o=this.coefficients;return e.copy(o[0]).multiplyScalar(.886227),e.addScaledVector(o[1],2*.511664*i),e.addScaledVector(o[2],2*.511664*r),e.addScaledVector(o[3],2*.511664*n),e.addScaledVector(o[4],2*.429043*n*i),e.addScaledVector(o[5],2*.429043*i*r),e.addScaledVector(o[6],.743125*r*r-.247708),e.addScaledVector(o[7],2*.429043*n*r),e.addScaledVector(o[8],.429043*(n*n-i*i)),e}add(t){for(let e=0;e<9;e++)this.coefficients[e].add(t.coefficients[e]);return this}addScaledSH(t,e){for(let n=0;n<9;n++)this.coefficients[n].addScaledVector(t.coefficients[n],e);return this}scale(t){for(let e=0;e<9;e++)this.coefficients[e].multiplyScalar(t);return this}lerp(t,e){for(let n=0;n<9;n++)this.coefficients[n].lerp(t.coefficients[n],e);return this}equals(t){for(let e=0;e<9;e++)if(!this.coefficients[e].equals(t.coefficients[e]))return!1;return!0}copy(t){return this.set(t.coefficients)}clone(){return new this.constructor().copy(this)}fromArray(t,e=0){let n=this.coefficients;for(let i=0;i<9;i++)n[i].fromArray(t,e+i*3);return this}toArray(t=[],e=0){let n=this.coefficients;for(let i=0;i<9;i++)n[i].toArray(t,e+i*3);return t}static getBasisAt(t,e){let n=t.x,i=t.y,r=t.z;e[0]=.282095,e[1]=.488603*i,e[2]=.488603*r,e[3]=.488603*n,e[4]=1.092548*n*i,e[5]=1.092548*i*r,e[6]=.315392*(3*r*r-1),e[7]=1.092548*n*r,e[8]=.546274*(n*n-i*i)}},uh=class extends Mi{constructor(t=new hh,e=1){super(void 0,e),this.isLightProbe=!0,this.sh=t}copy(t){return super.copy(t),this.sh.copy(t.sh),this}fromJSON(t){return this.intensity=t.intensity,this.sh.fromArray(t.sh),this}toJSON(t){let e=super.toJSON(t);return e.object.sh=this.sh.toArray(),e}},dh=class s extends _n{constructor(t){super(t),this.textures={}}load(t,e,n,i){let r=this,o=new ai(r.manager);o.setPath(r.path),o.setRequestHeader(r.requestHeader),o.setWithCredentials(r.withCredentials),o.load(t,function(a){try{e(r.parse(JSON.parse(a)))}catch(l){i?i(l):console.error(l),r.manager.itemError(t)}},n,i)}parse(t){let e=this.textures;function n(r){return e[r]===void 0&&console.warn("THREE.MaterialLoader: Undefined texture",r),e[r]}let i=this.createMaterialFromType(t.type);if(t.uuid!==void 0&&(i.uuid=t.uuid),t.name!==void 0&&(i.name=t.name),t.color!==void 0&&i.color!==void 0&&i.color.setHex(t.color),t.roughness!==void 0&&(i.roughness=t.roughness),t.metalness!==void 0&&(i.metalness=t.metalness),t.sheen!==void 0&&(i.sheen=t.sheen),t.sheenColor!==void 0&&(i.sheenColor=new Mt().setHex(t.sheenColor)),t.sheenRoughness!==void 0&&(i.sheenRoughness=t.sheenRoughness),t.emissive!==void 0&&i.emissive!==void 0&&i.emissive.setHex(t.emissive),t.specular!==void 0&&i.specular!==void 0&&i.specular.setHex(t.specular),t.specularIntensity!==void 0&&(i.specularIntensity=t.specularIntensity),t.specularColor!==void 0&&i.specularColor!==void 0&&i.specularColor.setHex(t.specularColor),t.shininess!==void 0&&(i.shininess=t.shininess),t.clearcoat!==void 0&&(i.clearcoat=t.clearcoat),t.clearcoatRoughness!==void 0&&(i.clearcoatRoughness=t.clearcoatRoughness),t.dispersion!==void 0&&(i.dispersion=t.dispersion),t.iridescence!==void 0&&(i.iridescence=t.iridescence),t.iridescenceIOR!==void 0&&(i.iridescenceIOR=t.iridescenceIOR),t.iridescenceThicknessRange!==void 0&&(i.iridescenceThicknessRange=t.iridescenceThicknessRange),t.transmission!==void 0&&(i.transmission=t.transmission),t.thickness!==void 0&&(i.thickness=t.thickness),t.attenuationDistance!==void 0&&(i.attenuationDistance=t.attenuationDistance),t.attenuationColor!==void 0&&i.attenuationColor!==void 0&&i.attenuationColor.setHex(t.attenuationColor),t.anisotropy!==void 0&&(i.anisotropy=t.anisotropy),t.anisotropyRotation!==void 0&&(i.anisotropyRotation=t.anisotropyRotation),t.fog!==void 0&&(i.fog=t.fog),t.flatShading!==void 0&&(i.flatShading=t.flatShading),t.blending!==void 0&&(i.blending=t.blending),t.combine!==void 0&&(i.combine=t.combine),t.side!==void 0&&(i.side=t.side),t.shadowSide!==void 0&&(i.shadowSide=t.shadowSide),t.opacity!==void 0&&(i.opacity=t.opacity),t.transparent!==void 0&&(i.transparent=t.transparent),t.alphaTest!==void 0&&(i.alphaTest=t.alphaTest),t.alphaHash!==void 0&&(i.alphaHash=t.alphaHash),t.depthFunc!==void 0&&(i.depthFunc=t.depthFunc),t.depthTest!==void 0&&(i.depthTest=t.depthTest),t.depthWrite!==void 0&&(i.depthWrite=t.depthWrite),t.colorWrite!==void 0&&(i.colorWrite=t.colorWrite),t.blendSrc!==void 0&&(i.blendSrc=t.blendSrc),t.blendDst!==void 0&&(i.blendDst=t.blendDst),t.blendEquation!==void 0&&(i.blendEquation=t.blendEquation),t.blendSrcAlpha!==void 0&&(i.blendSrcAlpha=t.blendSrcAlpha),t.blendDstAlpha!==void 0&&(i.blendDstAlpha=t.blendDstAlpha),t.blendEquationAlpha!==void 0&&(i.blendEquationAlpha=t.blendEquationAlpha),t.blendColor!==void 0&&i.blendColor!==void 0&&i.blendColor.setHex(t.blendColor),t.blendAlpha!==void 0&&(i.blendAlpha=t.blendAlpha),t.stencilWriteMask!==void 0&&(i.stencilWriteMask=t.stencilWriteMask),t.stencilFunc!==void 0&&(i.stencilFunc=t.stencilFunc),t.stencilRef!==void 0&&(i.stencilRef=t.stencilRef),t.stencilFuncMask!==void 0&&(i.stencilFuncMask=t.stencilFuncMask),t.stencilFail!==void 0&&(i.stencilFail=t.stencilFail),t.stencilZFail!==void 0&&(i.stencilZFail=t.stencilZFail),t.stencilZPass!==void 0&&(i.stencilZPass=t.stencilZPass),t.stencilWrite!==void 0&&(i.stencilWrite=t.stencilWrite),t.wireframe!==void 0&&(i.wireframe=t.wireframe),t.wireframeLinewidth!==void 0&&(i.wireframeLinewidth=t.wireframeLinewidth),t.wireframeLinecap!==void 0&&(i.wireframeLinecap=t.wireframeLinecap),t.wireframeLinejoin!==void 0&&(i.wireframeLinejoin=t.wireframeLinejoin),t.rotation!==void 0&&(i.rotation=t.rotation),t.linewidth!==void 0&&(i.linewidth=t.linewidth),t.dashSize!==void 0&&(i.dashSize=t.dashSize),t.gapSize!==void 0&&(i.gapSize=t.gapSize),t.scale!==void 0&&(i.scale=t.scale),t.polygonOffset!==void 0&&(i.polygonOffset=t.polygonOffset),t.polygonOffsetFactor!==void 0&&(i.polygonOffsetFactor=t.polygonOffsetFactor),t.polygonOffsetUnits!==void 0&&(i.polygonOffsetUnits=t.polygonOffsetUnits),t.dithering!==void 0&&(i.dithering=t.dithering),t.alphaToCoverage!==void 0&&(i.alphaToCoverage=t.alphaToCoverage),t.premultipliedAlpha!==void 0&&(i.premultipliedAlpha=t.premultipliedAlpha),t.forceSinglePass!==void 0&&(i.forceSinglePass=t.forceSinglePass),t.visible!==void 0&&(i.visible=t.visible),t.toneMapped!==void 0&&(i.toneMapped=t.toneMapped),t.userData!==void 0&&(i.userData=t.userData),t.vertexColors!==void 0&&(typeof t.vertexColors=="number"?i.vertexColors=t.vertexColors>0:i.vertexColors=t.vertexColors),t.uniforms!==void 0)for(let r in t.uniforms){let o=t.uniforms[r];switch(i.uniforms[r]={},o.type){case"t":i.uniforms[r].value=n(o.value);break;case"c":i.uniforms[r].value=new Mt().setHex(o.value);break;case"v2":i.uniforms[r].value=new nt().fromArray(o.value);break;case"v3":i.uniforms[r].value=new w().fromArray(o.value);break;case"v4":i.uniforms[r].value=new me().fromArray(o.value);break;case"m3":i.uniforms[r].value=new se().fromArray(o.value);break;case"m4":i.uniforms[r].value=new Xt().fromArray(o.value);break;default:i.uniforms[r].value=o.value}}if(t.defines!==void 0&&(i.defines=t.defines),t.vertexShader!==void 0&&(i.vertexShader=t.vertexShader),t.fragmentShader!==void 0&&(i.fragmentShader=t.fragmentShader),t.glslVersion!==void 0&&(i.glslVersion=t.glslVersion),t.extensions!==void 0)for(let r in t.extensions)i.extensions[r]=t.extensions[r];if(t.lights!==void 0&&(i.lights=t.lights),t.clipping!==void 0&&(i.clipping=t.clipping),t.size!==void 0&&(i.size=t.size),t.sizeAttenuation!==void 0&&(i.sizeAttenuation=t.sizeAttenuation),t.map!==void 0&&(i.map=n(t.map)),t.matcap!==void 0&&(i.matcap=n(t.matcap)),t.alphaMap!==void 0&&(i.alphaMap=n(t.alphaMap)),t.bumpMap!==void 0&&(i.bumpMap=n(t.bumpMap)),t.bumpScale!==void 0&&(i.bumpScale=t.bumpScale),t.normalMap!==void 0&&(i.normalMap=n(t.normalMap)),t.normalMapType!==void 0&&(i.normalMapType=t.normalMapType),t.normalScale!==void 0){let r=t.normalScale;Array.isArray(r)===!1&&(r=[r,r]),i.normalScale=new nt().fromArray(r)}return t.displacementMap!==void 0&&(i.displacementMap=n(t.displacementMap)),t.displacementScale!==void 0&&(i.displacementScale=t.displacementScale),t.displacementBias!==void 0&&(i.displacementBias=t.displacementBias),t.roughnessMap!==void 0&&(i.roughnessMap=n(t.roughnessMap)),t.metalnessMap!==void 0&&(i.metalnessMap=n(t.metalnessMap)),t.emissiveMap!==void 0&&(i.emissiveMap=n(t.emissiveMap)),t.emissiveIntensity!==void 0&&(i.emissiveIntensity=t.emissiveIntensity),t.specularMap!==void 0&&(i.specularMap=n(t.specularMap)),t.specularIntensityMap!==void 0&&(i.specularIntensityMap=n(t.specularIntensityMap)),t.specularColorMap!==void 0&&(i.specularColorMap=n(t.specularColorMap)),t.envMap!==void 0&&(i.envMap=n(t.envMap)),t.envMapRotation!==void 0&&i.envMapRotation.fromArray(t.envMapRotation),t.envMapIntensity!==void 0&&(i.envMapIntensity=t.envMapIntensity),t.reflectivity!==void 0&&(i.reflectivity=t.reflectivity),t.refractionRatio!==void 0&&(i.refractionRatio=t.refractionRatio),t.lightMap!==void 0&&(i.lightMap=n(t.lightMap)),t.lightMapIntensity!==void 0&&(i.lightMapIntensity=t.lightMapIntensity),t.aoMap!==void 0&&(i.aoMap=n(t.aoMap)),t.aoMapIntensity!==void 0&&(i.aoMapIntensity=t.aoMapIntensity),t.gradientMap!==void 0&&(i.gradientMap=n(t.gradientMap)),t.clearcoatMap!==void 0&&(i.clearcoatMap=n(t.clearcoatMap)),t.clearcoatRoughnessMap!==void 0&&(i.clearcoatRoughnessMap=n(t.clearcoatRoughnessMap)),t.clearcoatNormalMap!==void 0&&(i.clearcoatNormalMap=n(t.clearcoatNormalMap)),t.clearcoatNormalScale!==void 0&&(i.clearcoatNormalScale=new nt().fromArray(t.clearcoatNormalScale)),t.iridescenceMap!==void 0&&(i.iridescenceMap=n(t.iridescenceMap)),t.iridescenceThicknessMap!==void 0&&(i.iridescenceThicknessMap=n(t.iridescenceThicknessMap)),t.transmissionMap!==void 0&&(i.transmissionMap=n(t.transmissionMap)),t.thicknessMap!==void 0&&(i.thicknessMap=n(t.thicknessMap)),t.anisotropyMap!==void 0&&(i.anisotropyMap=n(t.anisotropyMap)),t.sheenColorMap!==void 0&&(i.sheenColorMap=n(t.sheenColorMap)),t.sheenRoughnessMap!==void 0&&(i.sheenRoughnessMap=n(t.sheenRoughnessMap)),i}setTextures(t){return this.textures=t,this}createMaterialFromType(t){return s.createMaterialFromType(t)}static createMaterialFromType(t){let e={ShadowMaterial:jc,SpriteMaterial:ma,RawShaderMaterial:no,ShaderMaterial:Te,PointsMaterial:xa,MeshPhysicalMaterial:Qc,MeshStandardMaterial:we,MeshPhongMaterial:$c,MeshToonMaterial:th,MeshNormalMaterial:io,MeshLambertMaterial:eh,MeshDepthMaterial:da,MeshDistanceMaterial:fa,MeshBasicMaterial:de,MeshMatcapMaterial:nh,LineDashedMaterial:ih,LineBasicMaterial:dn,Material:ln};return new e[t]}},Ia=class{static decodeText(t){if(console.warn("THREE.LoaderUtils: decodeText() has been deprecated with r165 and will be removed with r175. Use TextDecoder instead."),typeof TextDecoder<"u")return new TextDecoder().decode(t);let e="";for(let n=0,i=t.length;n<i;n++)e+=String.fromCharCode(t[n]);try{return decodeURIComponent(escape(e))}catch{return e}}static extractUrlBase(t){let e=t.lastIndexOf("/");return e===-1?"./":t.slice(0,e+1)}static resolveURL(t,e){return typeof t!="string"||t===""?"":(/^https?:\/\//i.test(e)&&/^\//.test(t)&&(e=e.replace(/(^https?:\/\/[^\/]+).*/i,"$1")),/^(https?:)?\/\//i.test(t)||/^data:.*,.*$/i.test(t)||/^blob:.*$/i.test(t)?t:e+t)}},fh=class extends $t{constructor(){super(),this.isInstancedBufferGeometry=!0,this.type="InstancedBufferGeometry",this.instanceCount=1/0}copy(t){return super.copy(t),this.instanceCount=t.instanceCount,this}toJSON(){let t=super.toJSON();return t.instanceCount=this.instanceCount,t.isInstancedBufferGeometry=!0,t}},ph=class extends _n{constructor(t){super(t)}load(t,e,n,i){let r=this,o=new ai(r.manager);o.setPath(r.path),o.setRequestHeader(r.requestHeader),o.setWithCredentials(r.withCredentials),o.load(t,function(a){try{e(r.parse(JSON.parse(a)))}catch(l){i?i(l):console.error(l),r.manager.itemError(t)}},n,i)}parse(t){let e={},n={};function i(f,m){if(e[m]!==void 0)return e[m];let g=f.interleavedBuffers[m],p=r(f,g.buffer),y=Hr(g.type,p),_=new sr(y,g.stride);return _.uuid=g.uuid,e[m]=_,_}function r(f,m){if(n[m]!==void 0)return n[m];let g=f.arrayBuffers[m],p=new Uint32Array(g).buffer;return n[m]=p,p}let o=t.isInstancedBufferGeometry?new fh:new $t,a=t.data.index;if(a!==void 0){let f=Hr(a.type,a.array);o.setIndex(new pe(f,1))}let l=t.data.attributes;for(let f in l){let m=l[f],x;if(m.isInterleavedBufferAttribute){let g=i(t.data,m.data);x=new vs(g,m.itemSize,m.offset,m.normalized)}else{let g=Hr(m.type,m.array),p=m.isInstancedBufferAttribute?Yi:pe;x=new p(g,m.itemSize,m.normalized)}m.name!==void 0&&(x.name=m.name),m.usage!==void 0&&x.setUsage(m.usage),o.setAttribute(f,x)}let c=t.data.morphAttributes;if(c)for(let f in c){let m=c[f],x=[];for(let g=0,p=m.length;g<p;g++){let y=m[g],_;if(y.isInterleavedBufferAttribute){let v=i(t.data,y.data);_=new vs(v,y.itemSize,y.offset,y.normalized)}else{let v=Hr(y.type,y.array);_=new pe(v,y.itemSize,y.normalized)}y.name!==void 0&&(_.name=y.name),x.push(_)}o.morphAttributes[f]=x}t.data.morphTargetsRelative&&(o.morphTargetsRelative=!0);let u=t.data.groups||t.data.drawcalls||t.data.offsets;if(u!==void 0)for(let f=0,m=u.length;f!==m;++f){let x=u[f];o.addGroup(x.start,x.count,x.materialIndex)}let d=t.data.boundingSphere;if(d!==void 0){let f=new w;d.center!==void 0&&f.fromArray(d.center),o.boundingSphere=new an(f,d.radius)}return t.name&&(o.name=t.name),t.userData&&(o.userData=t.userData),o}},Rd=class extends _n{constructor(t){super(t)}load(t,e,n,i){let r=this,o=this.path===""?Ia.extractUrlBase(t):this.path;this.resourcePath=this.resourcePath||o;let a=new ai(this.manager);a.setPath(this.path),a.setRequestHeader(this.requestHeader),a.setWithCredentials(this.withCredentials),a.load(t,function(l){let c=null;try{c=JSON.parse(l)}catch(u){i!==void 0&&i(u),console.error("THREE:ObjectLoader: Can't parse "+t+".",u.message);return}let h=c.metadata;if(h===void 0||h.type===void 0||h.type.toLowerCase()==="geometry"){i!==void 0&&i(new Error("THREE.ObjectLoader: Can't load "+t)),console.error("THREE.ObjectLoader: Can't load "+t);return}r.parse(c,e)},n,i)}async loadAsync(t,e){let n=this,i=this.path===""?Ia.extractUrlBase(t):this.path;this.resourcePath=this.resourcePath||i;let r=new ai(this.manager);r.setPath(this.path),r.setRequestHeader(this.requestHeader),r.setWithCredentials(this.withCredentials);let o=await r.loadAsync(t,e),a=JSON.parse(o),l=a.metadata;if(l===void 0||l.type===void 0||l.type.toLowerCase()==="geometry")throw new Error("THREE.ObjectLoader: Can't load "+t);return await n.parseAsync(a)}parse(t,e){let n=this.parseAnimations(t.animations),i=this.parseShapes(t.shapes),r=this.parseGeometries(t.geometries,i),o=this.parseImages(t.images,function(){e!==void 0&&e(c)}),a=this.parseTextures(t.textures,o),l=this.parseMaterials(t.materials,a),c=this.parseObject(t.object,r,l,a,n),h=this.parseSkeletons(t.skeletons,c);if(this.bindSkeletons(c,h),this.bindLightTargets(c),e!==void 0){let u=!1;for(let d in o)if(o[d].data instanceof HTMLImageElement){u=!0;break}u===!1&&e(c)}return c}async parseAsync(t){let e=this.parseAnimations(t.animations),n=this.parseShapes(t.shapes),i=this.parseGeometries(t.geometries,n),r=await this.parseImagesAsync(t.images),o=this.parseTextures(t.textures,r),a=this.parseMaterials(t.materials,o),l=this.parseObject(t.object,i,a,o,e),c=this.parseSkeletons(t.skeletons,l);return this.bindSkeletons(l,c),this.bindLightTargets(l),l}parseShapes(t){let e={};if(t!==void 0)for(let n=0,i=t.length;n<i;n++){let r=new Qe().fromJSON(t[n]);e[r.uuid]=r}return e}parseSkeletons(t,e){let n={},i={};if(e.traverse(function(r){r.isBone&&(i[r.uuid]=r)}),t!==void 0)for(let r=0,o=t.length;r<o;r++){let a=new Uc().fromJSON(t[r],i);n[a.uuid]=a}return n}parseGeometries(t,e){let n={};if(t!==void 0){let i=new ph;for(let r=0,o=t.length;r<o;r++){let a,l=t[r];switch(l.type){case"BufferGeometry":case"InstancedBufferGeometry":a=i.parse(l);break;default:l.type in d0?a=d0[l.type].fromJSON(l,e):console.warn(`THREE.ObjectLoader: Unsupported geometry type "${l.type}"`)}a.uuid=l.uuid,l.name!==void 0&&(a.name=l.name),l.userData!==void 0&&(a.userData=l.userData),n[l.uuid]=a}}return n}parseMaterials(t,e){let n={},i={};if(t!==void 0){let r=new dh;r.setTextures(e);for(let o=0,a=t.length;o<a;o++){let l=t[o];n[l.uuid]===void 0&&(n[l.uuid]=r.parse(l)),i[l.uuid]=n[l.uuid]}}return i}parseAnimations(t){let e={};if(t!==void 0)for(let n=0;n<t.length;n++){let i=t[n],r=dr.parse(i);e[r.uuid]=r}return e}parseImages(t,e){let n=this,i={},r;function o(l){return n.manager.itemStart(l),r.load(l,function(){n.manager.itemEnd(l)},void 0,function(){n.manager.itemError(l),n.manager.itemEnd(l)})}function a(l){if(typeof l=="string"){let c=l,h=/^(\/\/)|([a-z]+:(\/\/)?)/i.test(c)?c:n.resourcePath+c;return o(h)}else return l.data?{data:Hr(l.type,l.data),width:l.width,height:l.height}:null}if(t!==void 0&&t.length>0){let l=new Ca(e);r=new fr(l),r.setCrossOrigin(this.crossOrigin);for(let c=0,h=t.length;c<h;c++){let u=t[c],d=u.url;if(Array.isArray(d)){let f=[];for(let m=0,x=d.length;m<x;m++){let g=d[m],p=a(g);p!==null&&(p instanceof HTMLImageElement?f.push(p):f.push(new vn(p.data,p.width,p.height)))}i[u.uuid]=new Bi(f)}else{let f=a(u.url);i[u.uuid]=new Bi(f)}}}return i}async parseImagesAsync(t){let e=this,n={},i;async function r(o){if(typeof o=="string"){let a=o,l=/^(\/\/)|([a-z]+:(\/\/)?)/i.test(a)?a:e.resourcePath+a;return await i.loadAsync(l)}else return o.data?{data:Hr(o.type,o.data),width:o.width,height:o.height}:null}if(t!==void 0&&t.length>0){i=new fr(this.manager),i.setCrossOrigin(this.crossOrigin);for(let o=0,a=t.length;o<a;o++){let l=t[o],c=l.url;if(Array.isArray(c)){let h=[];for(let u=0,d=c.length;u<d;u++){let f=c[u],m=await r(f);m!==null&&(m instanceof HTMLImageElement?h.push(m):h.push(new vn(m.data,m.width,m.height)))}n[l.uuid]=new Bi(h)}else{let h=await r(l.url);n[l.uuid]=new Bi(h)}}}return n}parseTextures(t,e){function n(r,o){return typeof r=="number"?r:(console.warn("THREE.ObjectLoader.parseTexture: Constant should be in numeric form.",r),o[r])}let i={};if(t!==void 0)for(let r=0,o=t.length;r<o;r++){let a=t[r];a.image===void 0&&console.warn('THREE.ObjectLoader: No "image" specified for',a.uuid),e[a.image]===void 0&&console.warn("THREE.ObjectLoader: Undefined image",a.image);let l=e[a.image],c=l.data,h;Array.isArray(c)?(h=new tr,c.length===6&&(h.needsUpdate=!0)):(c&&c.data?h=new vn:h=new $e,c&&(h.needsUpdate=!0)),h.source=l,h.uuid=a.uuid,a.name!==void 0&&(h.name=a.name),a.mapping!==void 0&&(h.mapping=n(a.mapping,Cb)),a.channel!==void 0&&(h.channel=a.channel),a.offset!==void 0&&h.offset.fromArray(a.offset),a.repeat!==void 0&&h.repeat.fromArray(a.repeat),a.center!==void 0&&h.center.fromArray(a.center),a.rotation!==void 0&&(h.rotation=a.rotation),a.wrap!==void 0&&(h.wrapS=n(a.wrap[0],g0),h.wrapT=n(a.wrap[1],g0)),a.format!==void 0&&(h.format=a.format),a.internalFormat!==void 0&&(h.internalFormat=a.internalFormat),a.type!==void 0&&(h.type=a.type),a.colorSpace!==void 0&&(h.colorSpace=a.colorSpace),a.minFilter!==void 0&&(h.minFilter=n(a.minFilter,x0)),a.magFilter!==void 0&&(h.magFilter=n(a.magFilter,x0)),a.anisotropy!==void 0&&(h.anisotropy=a.anisotropy),a.flipY!==void 0&&(h.flipY=a.flipY),a.generateMipmaps!==void 0&&(h.generateMipmaps=a.generateMipmaps),a.premultiplyAlpha!==void 0&&(h.premultiplyAlpha=a.premultiplyAlpha),a.unpackAlignment!==void 0&&(h.unpackAlignment=a.unpackAlignment),a.compareFunction!==void 0&&(h.compareFunction=a.compareFunction),a.userData!==void 0&&(h.userData=a.userData),i[a.uuid]=h}return i}parseObject(t,e,n,i,r){let o;function a(d){return e[d]===void 0&&console.warn("THREE.ObjectLoader: Undefined geometry",d),e[d]}function l(d){if(d!==void 0){if(Array.isArray(d)){let f=[];for(let m=0,x=d.length;m<x;m++){let g=d[m];n[g]===void 0&&console.warn("THREE.ObjectLoader: Undefined material",g),f.push(n[g])}return f}return n[d]===void 0&&console.warn("THREE.ObjectLoader: Undefined material",d),n[d]}}function c(d){return i[d]===void 0&&console.warn("THREE.ObjectLoader: Undefined texture",d),i[d]}let h,u;switch(t.type){case"Scene":o=new vi,t.background!==void 0&&(Number.isInteger(t.background)?o.background=new Mt(t.background):o.background=c(t.background)),t.environment!==void 0&&(o.environment=c(t.environment)),t.fog!==void 0&&(t.fog.type==="Fog"?o.fog=new Pc(t.fog.color,t.fog.near,t.fog.far):t.fog.type==="FogExp2"&&(o.fog=new Cc(t.fog.color,t.fog.density)),t.fog.name!==""&&(o.fog.name=t.fog.name)),t.backgroundBlurriness!==void 0&&(o.backgroundBlurriness=t.backgroundBlurriness),t.backgroundIntensity!==void 0&&(o.backgroundIntensity=t.backgroundIntensity),t.backgroundRotation!==void 0&&o.backgroundRotation.fromArray(t.backgroundRotation),t.environmentIntensity!==void 0&&(o.environmentIntensity=t.environmentIntensity),t.environmentRotation!==void 0&&o.environmentRotation.fromArray(t.environmentRotation);break;case"PerspectiveCamera":o=new We(t.fov,t.aspect,t.near,t.far),t.focus!==void 0&&(o.focus=t.focus),t.zoom!==void 0&&(o.zoom=t.zoom),t.filmGauge!==void 0&&(o.filmGauge=t.filmGauge),t.filmOffset!==void 0&&(o.filmOffset=t.filmOffset),t.view!==void 0&&(o.view=Object.assign({},t.view));break;case"OrthographicCamera":o=new xi(t.left,t.right,t.top,t.bottom,t.near,t.far),t.zoom!==void 0&&(o.zoom=t.zoom),t.view!==void 0&&(o.view=Object.assign({},t.view));break;case"AmbientLight":o=new lh(t.color,t.intensity);break;case"DirectionalLight":o=new pr(t.color,t.intensity),o.target=t.target||"";break;case"PointLight":o=new ro(t.color,t.intensity,t.distance,t.decay);break;case"RectAreaLight":o=new ch(t.color,t.intensity,t.width,t.height);break;case"SpotLight":o=new ah(t.color,t.intensity,t.distance,t.angle,t.penumbra,t.decay),o.target=t.target||"";break;case"HemisphereLight":o=new so(t.color,t.groundColor,t.intensity);break;case"LightProbe":o=new uh().fromJSON(t);break;case"SkinnedMesh":h=a(t.geometry),u=l(t.material),o=new Lc(h,u),t.bindMode!==void 0&&(o.bindMode=t.bindMode),t.bindMatrix!==void 0&&o.bindMatrix.fromArray(t.bindMatrix),t.skeleton!==void 0&&(o.skeleton=t.skeleton);break;case"Mesh":h=a(t.geometry),u=l(t.material),o=new zt(h,u);break;case"InstancedMesh":h=a(t.geometry),u=l(t.material);let d=t.count,f=t.instanceMatrix,m=t.instanceColor;o=new Nc(h,u,d),o.instanceMatrix=new Yi(new Float32Array(f.array),16),m!==void 0&&(o.instanceColor=new Yi(new Float32Array(m.array),m.itemSize));break;case"BatchedMesh":h=a(t.geometry),u=l(t.material),o=new Oc(t.maxInstanceCount,t.maxVertexCount,t.maxIndexCount,u),o.geometry=h,o.perObjectFrustumCulled=t.perObjectFrustumCulled,o.sortObjects=t.sortObjects,o._drawRanges=t.drawRanges,o._reservedRanges=t.reservedRanges,o._visibility=t.visibility,o._active=t.active,o._bounds=t.bounds.map(x=>{let g=new un;g.min.fromArray(x.boxMin),g.max.fromArray(x.boxMax);let p=new an;return p.radius=x.sphereRadius,p.center.fromArray(x.sphereCenter),{boxInitialized:x.boxInitialized,box:g,sphereInitialized:x.sphereInitialized,sphere:p}}),o._maxInstanceCount=t.maxInstanceCount,o._maxVertexCount=t.maxVertexCount,o._maxIndexCount=t.maxIndexCount,o._geometryInitialized=t.geometryInitialized,o._geometryCount=t.geometryCount,o._matricesTexture=c(t.matricesTexture.uuid),t.colorsTexture!==void 0&&(o._colorsTexture=c(t.colorsTexture.uuid));break;case"LOD":o=new Dc;break;case"Line":o=new _i(a(t.geometry),l(t.material));break;case"LineLoop":o=new zc(a(t.geometry),l(t.material));break;case"LineSegments":o=new Kn(a(t.geometry),l(t.material));break;case"PointCloud":case"Points":o=new kc(a(t.geometry),l(t.material));break;case"Sprite":o=new Ic(l(t.material));break;case"Group":o=new At;break;case"Bone":o=new ga;break;default:o=new ye}if(o.uuid=t.uuid,t.name!==void 0&&(o.name=t.name),t.matrix!==void 0?(o.matrix.fromArray(t.matrix),t.matrixAutoUpdate!==void 0&&(o.matrixAutoUpdate=t.matrixAutoUpdate),o.matrixAutoUpdate&&o.matrix.decompose(o.position,o.quaternion,o.scale)):(t.position!==void 0&&o.position.fromArray(t.position),t.rotation!==void 0&&o.rotation.fromArray(t.rotation),t.quaternion!==void 0&&o.quaternion.fromArray(t.quaternion),t.scale!==void 0&&o.scale.fromArray(t.scale)),t.up!==void 0&&o.up.fromArray(t.up),t.castShadow!==void 0&&(o.castShadow=t.castShadow),t.receiveShadow!==void 0&&(o.receiveShadow=t.receiveShadow),t.shadow&&(t.shadow.intensity!==void 0&&(o.shadow.intensity=t.shadow.intensity),t.shadow.bias!==void 0&&(o.shadow.bias=t.shadow.bias),t.shadow.normalBias!==void 0&&(o.shadow.normalBias=t.shadow.normalBias),t.shadow.radius!==void 0&&(o.shadow.radius=t.shadow.radius),t.shadow.mapSize!==void 0&&o.shadow.mapSize.fromArray(t.shadow.mapSize),t.shadow.camera!==void 0&&(o.shadow.camera=this.parseObject(t.shadow.camera))),t.visible!==void 0&&(o.visible=t.visible),t.frustumCulled!==void 0&&(o.frustumCulled=t.frustumCulled),t.renderOrder!==void 0&&(o.renderOrder=t.renderOrder),t.userData!==void 0&&(o.userData=t.userData),t.layers!==void 0&&(o.layers.mask=t.layers),t.children!==void 0){let d=t.children;for(let f=0;f<d.length;f++)o.add(this.parseObject(d[f],e,n,i,r))}if(t.animations!==void 0){let d=t.animations;for(let f=0;f<d.length;f++){let m=d[f];o.animations.push(r[m])}}if(t.type==="LOD"){t.autoUpdate!==void 0&&(o.autoUpdate=t.autoUpdate);let d=t.levels;for(let f=0;f<d.length;f++){let m=d[f],x=o.getObjectByProperty("uuid",m.object);x!==void 0&&o.addLevel(x,m.distance,m.hysteresis)}}return o}bindSkeletons(t,e){Object.keys(e).length!==0&&t.traverse(function(n){if(n.isSkinnedMesh===!0&&n.skeleton!==void 0){let i=e[n.skeleton];i===void 0?console.warn("THREE.ObjectLoader: No skeleton found with UUID:",n.skeleton):n.bind(i,n.bindMatrix)}})}bindLightTargets(t){t.traverse(function(e){if(e.isDirectionalLight||e.isSpotLight){let n=e.target,i=t.getObjectByProperty("uuid",n);i!==void 0?e.target=i:e.target=new ye}})}},Cb={UVMapping:Eh,CubeReflectionMapping:Vi,CubeRefractionMapping:xs,EquirectangularReflectionMapping:ea,EquirectangularRefractionMapping:na,CubeUVReflectionMapping:co},g0={RepeatWrapping:Sn,ClampToEdgeWrapping:qn,MirroredRepeatWrapping:ia},x0={NearestFilter:je,NearestMipmapNearestFilter:uf,NearestMipmapLinearFilter:kr,LinearFilter:Ve,LinearMipmapNearestFilter:Wo,LinearMipmapLinearFilter:fi},Cd=class extends _n{constructor(t){super(t),this.isImageBitmapLoader=!0,typeof createImageBitmap>"u"&&console.warn("THREE.ImageBitmapLoader: createImageBitmap() not supported."),typeof fetch>"u"&&console.warn("THREE.ImageBitmapLoader: fetch() not supported."),this.options={premultiplyAlpha:"none"}}setOptions(t){return this.options=t,this}load(t,e,n,i){t===void 0&&(t=""),this.path!==void 0&&(t=this.path+t),t=this.manager.resolveURL(t);let r=this,o=zi.get(t);if(o!==void 0){if(r.manager.itemStart(t),o.then){o.then(c=>{e&&e(c),r.manager.itemEnd(t)}).catch(c=>{i&&i(c)});return}return setTimeout(function(){e&&e(o),r.manager.itemEnd(t)},0),o}let a={};a.credentials=this.crossOrigin==="anonymous"?"same-origin":"include",a.headers=this.requestHeader;let l=fetch(t,a).then(function(c){return c.blob()}).then(function(c){return createImageBitmap(c,Object.assign(r.options,{colorSpaceConversion:"none"}))}).then(function(c){return zi.add(t,c),e&&e(c),r.manager.itemEnd(t),c}).catch(function(c){i&&i(c),zi.remove(t),r.manager.itemError(t),r.manager.itemEnd(t)});zi.add(t,l),r.manager.itemStart(t)}},Nl,Da=class{static getContext(){return Nl===void 0&&(Nl=new(window.AudioContext||window.webkitAudioContext)),Nl}static setContext(t){Nl=t}},Pd=class extends _n{constructor(t){super(t)}load(t,e,n,i){let r=this,o=new ai(this.manager);o.setResponseType("arraybuffer"),o.setPath(this.path),o.setRequestHeader(this.requestHeader),o.setWithCredentials(this.withCredentials),o.load(t,function(l){try{let c=l.slice(0);Da.getContext().decodeAudioData(c,function(u){e(u)}).catch(a)}catch(c){a(c)}},n,i);function a(l){i?i(l):console.error(l),r.manager.itemError(t)}}},v0=new Xt,_0=new Xt,zs=new Xt,Id=class{constructor(){this.type="StereoCamera",this.aspect=1,this.eyeSep=.064,this.cameraL=new We,this.cameraL.layers.enable(1),this.cameraL.matrixAutoUpdate=!1,this.cameraR=new We,this.cameraR.layers.enable(2),this.cameraR.matrixAutoUpdate=!1,this._cache={focus:null,fov:null,aspect:null,near:null,far:null,zoom:null,eyeSep:null}}update(t){let e=this._cache;if(e.focus!==t.focus||e.fov!==t.fov||e.aspect!==t.aspect*this.aspect||e.near!==t.near||e.far!==t.far||e.zoom!==t.zoom||e.eyeSep!==this.eyeSep){e.focus=t.focus,e.fov=t.fov,e.aspect=t.aspect*this.aspect,e.near=t.near,e.far=t.far,e.zoom=t.zoom,e.eyeSep=this.eyeSep,zs.copy(t.projectionMatrix);let i=e.eyeSep/2,r=i*e.near/e.focus,o=e.near*Math.tan(Qs*e.fov*.5)/e.zoom,a,l;_0.elements[12]=-i,v0.elements[12]=i,a=-o*e.aspect+r,l=o*e.aspect+r,zs.elements[0]=2*e.near/(l-a),zs.elements[8]=(l+a)/(l-a),this.cameraL.projectionMatrix.copy(zs),a=-o*e.aspect-r,l=o*e.aspect-r,zs.elements[0]=2*e.near/(l-a),zs.elements[8]=(l+a)/(l-a),this.cameraR.projectionMatrix.copy(zs)}this.cameraL.matrixWorld.copy(t.matrixWorld).multiply(_0),this.cameraR.matrixWorld.copy(t.matrixWorld).multiply(v0)}},bs=class{constructor(t=!0){this.autoStart=t,this.startTime=0,this.oldTime=0,this.elapsedTime=0,this.running=!1}start(){this.startTime=y0(),this.oldTime=this.startTime,this.elapsedTime=0,this.running=!0}stop(){this.getElapsedTime(),this.running=!1,this.autoStart=!1}getElapsedTime(){return this.getDelta(),this.elapsedTime}getDelta(){let t=0;if(this.autoStart&&!this.running)return this.start(),0;if(this.running){let e=y0();t=(e-this.oldTime)/1e3,this.oldTime=e,this.elapsedTime+=t}return t}};function y0(){return performance.now()}var ks=new w,M0=new en,Pb=new w,Hs=new w,Dd=class extends ye{constructor(){super(),this.type="AudioListener",this.context=Da.getContext(),this.gain=this.context.createGain(),this.gain.connect(this.context.destination),this.filter=null,this.timeDelta=0,this._clock=new bs}getInput(){return this.gain}removeFilter(){return this.filter!==null&&(this.gain.disconnect(this.filter),this.filter.disconnect(this.context.destination),this.gain.connect(this.context.destination),this.filter=null),this}getFilter(){return this.filter}setFilter(t){return this.filter!==null?(this.gain.disconnect(this.filter),this.filter.disconnect(this.context.destination)):this.gain.disconnect(this.context.destination),this.filter=t,this.gain.connect(this.filter),this.filter.connect(this.context.destination),this}getMasterVolume(){return this.gain.gain.value}setMasterVolume(t){return this.gain.gain.setTargetAtTime(t,this.context.currentTime,.01),this}updateMatrixWorld(t){super.updateMatrixWorld(t);let e=this.context.listener,n=this.up;if(this.timeDelta=this._clock.getDelta(),this.matrixWorld.decompose(ks,M0,Pb),Hs.set(0,0,-1).applyQuaternion(M0),e.positionX){let i=this.context.currentTime+this.timeDelta;e.positionX.linearRampToValueAtTime(ks.x,i),e.positionY.linearRampToValueAtTime(ks.y,i),e.positionZ.linearRampToValueAtTime(ks.z,i),e.forwardX.linearRampToValueAtTime(Hs.x,i),e.forwardY.linearRampToValueAtTime(Hs.y,i),e.forwardZ.linearRampToValueAtTime(Hs.z,i),e.upX.linearRampToValueAtTime(n.x,i),e.upY.linearRampToValueAtTime(n.y,i),e.upZ.linearRampToValueAtTime(n.z,i)}else e.setPosition(ks.x,ks.y,ks.z),e.setOrientation(Hs.x,Hs.y,Hs.z,n.x,n.y,n.z)}},mh=class extends ye{constructor(t){super(),this.type="Audio",this.listener=t,this.context=t.context,this.gain=this.context.createGain(),this.gain.connect(t.getInput()),this.autoplay=!1,this.buffer=null,this.detune=0,this.loop=!1,this.loopStart=0,this.loopEnd=0,this.offset=0,this.duration=void 0,this.playbackRate=1,this.isPlaying=!1,this.hasPlaybackControl=!0,this.source=null,this.sourceType="empty",this._startedAt=0,this._progress=0,this._connected=!1,this.filters=[]}getOutput(){return this.gain}setNodeSource(t){return this.hasPlaybackControl=!1,this.sourceType="audioNode",this.source=t,this.connect(),this}setMediaElementSource(t){return this.hasPlaybackControl=!1,this.sourceType="mediaNode",this.source=this.context.createMediaElementSource(t),this.connect(),this}setMediaStreamSource(t){return this.hasPlaybackControl=!1,this.sourceType="mediaStreamNode",this.source=this.context.createMediaStreamSource(t),this.connect(),this}setBuffer(t){return this.buffer=t,this.sourceType="buffer",this.autoplay&&this.play(),this}play(t=0){if(this.isPlaying===!0){console.warn("THREE.Audio: Audio is already playing.");return}if(this.hasPlaybackControl===!1){console.warn("THREE.Audio: this Audio has no playback control.");return}this._startedAt=this.context.currentTime+t;let e=this.context.createBufferSource();return e.buffer=this.buffer,e.loop=this.loop,e.loopStart=this.loopStart,e.loopEnd=this.loopEnd,e.onended=this.onEnded.bind(this),e.start(this._startedAt,this._progress+this.offset,this.duration),this.isPlaying=!0,this.source=e,this.setDetune(this.detune),this.setPlaybackRate(this.playbackRate),this.connect()}pause(){if(this.hasPlaybackControl===!1){console.warn("THREE.Audio: this Audio has no playback control.");return}return this.isPlaying===!0&&(this._progress+=Math.max(this.context.currentTime-this._startedAt,0)*this.playbackRate,this.loop===!0&&(this._progress=this._progress%(this.duration||this.buffer.duration)),this.source.stop(),this.source.onended=null,this.isPlaying=!1),this}stop(t=0){if(this.hasPlaybackControl===!1){console.warn("THREE.Audio: this Audio has no playback control.");return}return this._progress=0,this.source!==null&&(this.source.stop(this.context.currentTime+t),this.source.onended=null),this.isPlaying=!1,this}connect(){if(this.filters.length>0){this.source.connect(this.filters[0]);for(let t=1,e=this.filters.length;t<e;t++)this.filters[t-1].connect(this.filters[t]);this.filters[this.filters.length-1].connect(this.getOutput())}else this.source.connect(this.getOutput());return this._connected=!0,this}disconnect(){if(this._connected!==!1){if(this.filters.length>0){this.source.disconnect(this.filters[0]);for(let t=1,e=this.filters.length;t<e;t++)this.filters[t-1].disconnect(this.filters[t]);this.filters[this.filters.length-1].disconnect(this.getOutput())}else this.source.disconnect(this.getOutput());return this._connected=!1,this}}getFilters(){return this.filters}setFilters(t){return t||(t=[]),this._connected===!0?(this.disconnect(),this.filters=t.slice(),this.connect()):this.filters=t.slice(),this}setDetune(t){return this.detune=t,this.isPlaying===!0&&this.source.detune!==void 0&&this.source.detune.setTargetAtTime(this.detune,this.context.currentTime,.01),this}getDetune(){return this.detune}getFilter(){return this.getFilters()[0]}setFilter(t){return this.setFilters(t?[t]:[])}setPlaybackRate(t){if(this.hasPlaybackControl===!1){console.warn("THREE.Audio: this Audio has no playback control.");return}return this.playbackRate=t,this.isPlaying===!0&&this.source.playbackRate.setTargetAtTime(this.playbackRate,this.context.currentTime,.01),this}getPlaybackRate(){return this.playbackRate}onEnded(){this.isPlaying=!1}getLoop(){return this.hasPlaybackControl===!1?(console.warn("THREE.Audio: this Audio has no playback control."),!1):this.loop}setLoop(t){if(this.hasPlaybackControl===!1){console.warn("THREE.Audio: this Audio has no playback control.");return}return this.loop=t,this.isPlaying===!0&&(this.source.loop=this.loop),this}setLoopStart(t){return this.loopStart=t,this}setLoopEnd(t){return this.loopEnd=t,this}getVolume(){return this.gain.gain.value}setVolume(t){return this.gain.gain.setTargetAtTime(t,this.context.currentTime,.01),this}},Vs=new w,b0=new en,Ib=new w,Gs=new w,Ld=class extends mh{constructor(t){super(t),this.panner=this.context.createPanner(),this.panner.panningModel="HRTF",this.panner.connect(this.gain)}connect(){super.connect(),this.panner.connect(this.gain)}disconnect(){super.disconnect(),this.panner.disconnect(this.gain)}getOutput(){return this.panner}getRefDistance(){return this.panner.refDistance}setRefDistance(t){return this.panner.refDistance=t,this}getRolloffFactor(){return this.panner.rolloffFactor}setRolloffFactor(t){return this.panner.rolloffFactor=t,this}getDistanceModel(){return this.panner.distanceModel}setDistanceModel(t){return this.panner.distanceModel=t,this}getMaxDistance(){return this.panner.maxDistance}setMaxDistance(t){return this.panner.maxDistance=t,this}setDirectionalCone(t,e,n){return this.panner.coneInnerAngle=t,this.panner.coneOuterAngle=e,this.panner.coneOuterGain=n,this}updateMatrixWorld(t){if(super.updateMatrixWorld(t),this.hasPlaybackControl===!0&&this.isPlaying===!1)return;this.matrixWorld.decompose(Vs,b0,Ib),Gs.set(0,0,1).applyQuaternion(b0);let e=this.panner;if(e.positionX){let n=this.context.currentTime+this.listener.timeDelta;e.positionX.linearRampToValueAtTime(Vs.x,n),e.positionY.linearRampToValueAtTime(Vs.y,n),e.positionZ.linearRampToValueAtTime(Vs.z,n),e.orientationX.linearRampToValueAtTime(Gs.x,n),e.orientationY.linearRampToValueAtTime(Gs.y,n),e.orientationZ.linearRampToValueAtTime(Gs.z,n)}else e.setPosition(Vs.x,Vs.y,Vs.z),e.setOrientation(Gs.x,Gs.y,Gs.z)}},Ud=class{constructor(t,e=2048){this.analyser=t.context.createAnalyser(),this.analyser.fftSize=e,this.data=new Uint8Array(this.analyser.frequencyBinCount),t.getOutput().connect(this.analyser)}getFrequencyData(){return this.analyser.getByteFrequencyData(this.data),this.data}getAverageFrequency(){let t=0,e=this.getFrequencyData();for(let n=0;n<e.length;n++)t+=e[n];return t/e.length}},gh=class{constructor(t,e,n){this.binding=t,this.valueSize=n;let i,r,o;switch(e){case"quaternion":i=this._slerp,r=this._slerpAdditive,o=this._setAdditiveIdentityQuaternion,this.buffer=new Float64Array(n*6),this._workIndex=5;break;case"string":case"bool":i=this._select,r=this._select,o=this._setAdditiveIdentityOther,this.buffer=new Array(n*5);break;default:i=this._lerp,r=this._lerpAdditive,o=this._setAdditiveIdentityNumeric,this.buffer=new Float64Array(n*5)}this._mixBufferRegion=i,this._mixBufferRegionAdditive=r,this._setIdentity=o,this._origIndex=3,this._addIndex=4,this.cumulativeWeight=0,this.cumulativeWeightAdditive=0,this.useCount=0,this.referenceCount=0}accumulate(t,e){let n=this.buffer,i=this.valueSize,r=t*i+i,o=this.cumulativeWeight;if(o===0){for(let a=0;a!==i;++a)n[r+a]=n[a];o=e}else{o+=e;let a=e/o;this._mixBufferRegion(n,r,0,a,i)}this.cumulativeWeight=o}accumulateAdditive(t){let e=this.buffer,n=this.valueSize,i=n*this._addIndex;this.cumulativeWeightAdditive===0&&this._setIdentity(),this._mixBufferRegionAdditive(e,i,0,t,n),this.cumulativeWeightAdditive+=t}apply(t){let e=this.valueSize,n=this.buffer,i=t*e+e,r=this.cumulativeWeight,o=this.cumulativeWeightAdditive,a=this.binding;if(this.cumulativeWeight=0,this.cumulativeWeightAdditive=0,r<1){let l=e*this._origIndex;this._mixBufferRegion(n,i,l,1-r,e)}o>0&&this._mixBufferRegionAdditive(n,i,this._addIndex*e,1,e);for(let l=e,c=e+e;l!==c;++l)if(n[l]!==n[l+e]){a.setValue(n,i);break}}saveOriginalState(){let t=this.binding,e=this.buffer,n=this.valueSize,i=n*this._origIndex;t.getValue(e,i);for(let r=n,o=i;r!==o;++r)e[r]=e[i+r%n];this._setIdentity(),this.cumulativeWeight=0,this.cumulativeWeightAdditive=0}restoreOriginalState(){let t=this.valueSize*3;this.binding.setValue(this.buffer,t)}_setAdditiveIdentityNumeric(){let t=this._addIndex*this.valueSize,e=t+this.valueSize;for(let n=t;n<e;n++)this.buffer[n]=0}_setAdditiveIdentityQuaternion(){this._setAdditiveIdentityNumeric(),this.buffer[this._addIndex*this.valueSize+3]=1}_setAdditiveIdentityOther(){let t=this._origIndex*this.valueSize,e=this._addIndex*this.valueSize;for(let n=0;n<this.valueSize;n++)this.buffer[e+n]=this.buffer[t+n]}_select(t,e,n,i,r){if(i>=.5)for(let o=0;o!==r;++o)t[e+o]=t[n+o]}_slerp(t,e,n,i){en.slerpFlat(t,e,t,e,t,n,i)}_slerpAdditive(t,e,n,i,r){let o=this._workIndex*r;en.multiplyQuaternionsFlat(t,o,t,e,t,n),en.slerpFlat(t,e,t,e,t,o,i)}_lerp(t,e,n,i,r){let o=1-i;for(let a=0;a!==r;++a){let l=e+a;t[l]=t[l]*o+t[n+a]*i}}_lerpAdditive(t,e,n,i,r){for(let o=0;o!==r;++o){let a=e+o;t[a]=t[a]+t[n+o]*i}}},Rf="\\[\\]\\.:\\/",Db=new RegExp("["+Rf+"]","g"),Cf="[^"+Rf+"]",Lb="[^"+Rf.replace("\\.","")+"]",Ub=/((?:WC+[\/:])*)/.source.replace("WC",Cf),Nb=/(WCOD+)?/.source.replace("WCOD",Lb),Ob=/(?:\.(WC+)(?:\[(.+)\])?)?/.source.replace("WC",Cf),Fb=/\.(WC+)(?:\[(.+)\])?/.source.replace("WC",Cf),Bb=new RegExp("^"+Ub+Nb+Ob+Fb+"$"),zb=["material","materials","bones","map"],Nd=class{constructor(t,e,n){let i=n||Se.parseTrackName(e);this._targetGroup=t,this._bindings=t.subscribe_(e,i)}getValue(t,e){this.bind();let n=this._targetGroup.nCachedObjects_,i=this._bindings[n];i!==void 0&&i.getValue(t,e)}setValue(t,e){let n=this._bindings;for(let i=this._targetGroup.nCachedObjects_,r=n.length;i!==r;++i)n[i].setValue(t,e)}bind(){let t=this._bindings;for(let e=this._targetGroup.nCachedObjects_,n=t.length;e!==n;++e)t[e].bind()}unbind(){let t=this._bindings;for(let e=this._targetGroup.nCachedObjects_,n=t.length;e!==n;++e)t[e].unbind()}},Se=class s{constructor(t,e,n){this.path=e,this.parsedPath=n||s.parseTrackName(e),this.node=s.findNode(t,this.parsedPath.nodeName),this.rootNode=t,this.getValue=this._getValue_unbound,this.setValue=this._setValue_unbound}static create(t,e,n){return t&&t.isAnimationObjectGroup?new s.Composite(t,e,n):new s(t,e,n)}static sanitizeNodeName(t){return t.replace(/\s/g,"_").replace(Db,"")}static parseTrackName(t){let e=Bb.exec(t);if(e===null)throw new Error("PropertyBinding: Cannot parse trackName: "+t);let n={nodeName:e[2],objectName:e[3],objectIndex:e[4],propertyName:e[5],propertyIndex:e[6]},i=n.nodeName&&n.nodeName.lastIndexOf(".");if(i!==void 0&&i!==-1){let r=n.nodeName.substring(i+1);zb.indexOf(r)!==-1&&(n.nodeName=n.nodeName.substring(0,i),n.objectName=r)}if(n.propertyName===null||n.propertyName.length===0)throw new Error("PropertyBinding: can not parse propertyName from trackName: "+t);return n}static findNode(t,e){if(e===void 0||e===""||e==="."||e===-1||e===t.name||e===t.uuid)return t;if(t.skeleton){let n=t.skeleton.getBoneByName(e);if(n!==void 0)return n}if(t.children){let n=function(r){for(let o=0;o<r.length;o++){let a=r[o];if(a.name===e||a.uuid===e)return a;let l=n(a.children);if(l)return l}return null},i=n(t.children);if(i)return i}return null}_getValue_unavailable(){}_setValue_unavailable(){}_getValue_direct(t,e){t[e]=this.targetObject[this.propertyName]}_getValue_array(t,e){let n=this.resolvedProperty;for(let i=0,r=n.length;i!==r;++i)t[e++]=n[i]}_getValue_arrayElement(t,e){t[e]=this.resolvedProperty[this.propertyIndex]}_getValue_toArray(t,e){this.resolvedProperty.toArray(t,e)}_setValue_direct(t,e){this.targetObject[this.propertyName]=t[e]}_setValue_direct_setNeedsUpdate(t,e){this.targetObject[this.propertyName]=t[e],this.targetObject.needsUpdate=!0}_setValue_direct_setMatrixWorldNeedsUpdate(t,e){this.targetObject[this.propertyName]=t[e],this.targetObject.matrixWorldNeedsUpdate=!0}_setValue_array(t,e){let n=this.resolvedProperty;for(let i=0,r=n.length;i!==r;++i)n[i]=t[e++]}_setValue_array_setNeedsUpdate(t,e){let n=this.resolvedProperty;for(let i=0,r=n.length;i!==r;++i)n[i]=t[e++];this.targetObject.needsUpdate=!0}_setValue_array_setMatrixWorldNeedsUpdate(t,e){let n=this.resolvedProperty;for(let i=0,r=n.length;i!==r;++i)n[i]=t[e++];this.targetObject.matrixWorldNeedsUpdate=!0}_setValue_arrayElement(t,e){this.resolvedProperty[this.propertyIndex]=t[e]}_setValue_arrayElement_setNeedsUpdate(t,e){this.resolvedProperty[this.propertyIndex]=t[e],this.targetObject.needsUpdate=!0}_setValue_arrayElement_setMatrixWorldNeedsUpdate(t,e){this.resolvedProperty[this.propertyIndex]=t[e],this.targetObject.matrixWorldNeedsUpdate=!0}_setValue_fromArray(t,e){this.resolvedProperty.fromArray(t,e)}_setValue_fromArray_setNeedsUpdate(t,e){this.resolvedProperty.fromArray(t,e),this.targetObject.needsUpdate=!0}_setValue_fromArray_setMatrixWorldNeedsUpdate(t,e){this.resolvedProperty.fromArray(t,e),this.targetObject.matrixWorldNeedsUpdate=!0}_getValue_unbound(t,e){this.bind(),this.getValue(t,e)}_setValue_unbound(t,e){this.bind(),this.setValue(t,e)}bind(){let t=this.node,e=this.parsedPath,n=e.objectName,i=e.propertyName,r=e.propertyIndex;if(t||(t=s.findNode(this.rootNode,e.nodeName),this.node=t),this.getValue=this._getValue_unavailable,this.setValue=this._setValue_unavailable,!t){console.warn("THREE.PropertyBinding: No target node found for track: "+this.path+".");return}if(n){let c=e.objectIndex;switch(n){case"materials":if(!t.material){console.error("THREE.PropertyBinding: Can not bind to material as node does not have a material.",this);return}if(!t.material.materials){console.error("THREE.PropertyBinding: Can not bind to material.materials as node.material does not have a materials array.",this);return}t=t.material.materials;break;case"bones":if(!t.skeleton){console.error("THREE.PropertyBinding: Can not bind to bones as node does not have a skeleton.",this);return}t=t.skeleton.bones;for(let h=0;h<t.length;h++)if(t[h].name===c){c=h;break}break;case"map":if("map"in t){t=t.map;break}if(!t.material){console.error("THREE.PropertyBinding: Can not bind to material as node does not have a material.",this);return}if(!t.material.map){console.error("THREE.PropertyBinding: Can not bind to material.map as node.material does not have a map.",this);return}t=t.material.map;break;default:if(t[n]===void 0){console.error("THREE.PropertyBinding: Can not bind to objectName of node undefined.",this);return}t=t[n]}if(c!==void 0){if(t[c]===void 0){console.error("THREE.PropertyBinding: Trying to bind to objectIndex of objectName, but is undefined.",this,t);return}t=t[c]}}let o=t[i];if(o===void 0){let c=e.nodeName;console.error("THREE.PropertyBinding: Trying to update property for track: "+c+"."+i+" but it wasn't found.",t);return}let a=this.Versioning.None;this.targetObject=t,t.needsUpdate!==void 0?a=this.Versioning.NeedsUpdate:t.matrixWorldNeedsUpdate!==void 0&&(a=this.Versioning.MatrixWorldNeedsUpdate);let l=this.BindingType.Direct;if(r!==void 0){if(i==="morphTargetInfluences"){if(!t.geometry){console.error("THREE.PropertyBinding: Can not bind to morphTargetInfluences because node does not have a geometry.",this);return}if(!t.geometry.morphAttributes){console.error("THREE.PropertyBinding: Can not bind to morphTargetInfluences because node does not have a geometry.morphAttributes.",this);return}t.morphTargetDictionary[r]!==void 0&&(r=t.morphTargetDictionary[r])}l=this.BindingType.ArrayElement,this.resolvedProperty=o,this.propertyIndex=r}else o.fromArray!==void 0&&o.toArray!==void 0?(l=this.BindingType.HasFromToArray,this.resolvedProperty=o):Array.isArray(o)?(l=this.BindingType.EntireArray,this.resolvedProperty=o):this.propertyName=i;this.getValue=this.GetterByBindingType[l],this.setValue=this.SetterByBindingTypeAndVersioning[l][a]}unbind(){this.node=null,this.getValue=this._getValue_unbound,this.setValue=this._setValue_unbound}};Se.Composite=Nd;Se.prototype.BindingType={Direct:0,EntireArray:1,ArrayElement:2,HasFromToArray:3};Se.prototype.Versioning={None:0,NeedsUpdate:1,MatrixWorldNeedsUpdate:2};Se.prototype.GetterByBindingType=[Se.prototype._getValue_direct,Se.prototype._getValue_array,Se.prototype._getValue_arrayElement,Se.prototype._getValue_toArray];Se.prototype.SetterByBindingTypeAndVersioning=[[Se.prototype._setValue_direct,Se.prototype._setValue_direct_setNeedsUpdate,Se.prototype._setValue_direct_setMatrixWorldNeedsUpdate],[Se.prototype._setValue_array,Se.prototype._setValue_array_setNeedsUpdate,Se.prototype._setValue_array_setMatrixWorldNeedsUpdate],[Se.prototype._setValue_arrayElement,Se.prototype._setValue_arrayElement_setNeedsUpdate,Se.prototype._setValue_arrayElement_setMatrixWorldNeedsUpdate],[Se.prototype._setValue_fromArray,Se.prototype._setValue_fromArray_setNeedsUpdate,Se.prototype._setValue_fromArray_setMatrixWorldNeedsUpdate]];var Od=class{constructor(){this.isAnimationObjectGroup=!0,this.uuid=zn(),this._objects=Array.prototype.slice.call(arguments),this.nCachedObjects_=0;let t={};this._indicesByUUID=t;for(let n=0,i=arguments.length;n!==i;++n)t[arguments[n].uuid]=n;this._paths=[],this._parsedPaths=[],this._bindings=[],this._bindingsIndicesByPath={};let e=this;this.stats={objects:{get total(){return e._objects.length},get inUse(){return this.total-e.nCachedObjects_}},get bindingsPerObject(){return e._bindings.length}}}add(){let t=this._objects,e=this._indicesByUUID,n=this._paths,i=this._parsedPaths,r=this._bindings,o=r.length,a,l=t.length,c=this.nCachedObjects_;for(let h=0,u=arguments.length;h!==u;++h){let d=arguments[h],f=d.uuid,m=e[f];if(m===void 0){m=l++,e[f]=m,t.push(d);for(let x=0,g=o;x!==g;++x)r[x].push(new Se(d,n[x],i[x]))}else if(m<c){a=t[m];let x=--c,g=t[x];e[g.uuid]=m,t[m]=g,e[f]=x,t[x]=d;for(let p=0,y=o;p!==y;++p){let _=r[p],v=_[x],R=_[m];_[m]=v,R===void 0&&(R=new Se(d,n[p],i[p])),_[x]=R}}else t[m]!==a&&console.error("THREE.AnimationObjectGroup: Different objects with the same UUID detected. Clean the caches or recreate your infrastructure when reloading scenes.")}this.nCachedObjects_=c}remove(){let t=this._objects,e=this._indicesByUUID,n=this._bindings,i=n.length,r=this.nCachedObjects_;for(let o=0,a=arguments.length;o!==a;++o){let l=arguments[o],c=l.uuid,h=e[c];if(h!==void 0&&h>=r){let u=r++,d=t[u];e[d.uuid]=h,t[h]=d,e[c]=u,t[u]=l;for(let f=0,m=i;f!==m;++f){let x=n[f],g=x[u],p=x[h];x[h]=g,x[u]=p}}}this.nCachedObjects_=r}uncache(){let t=this._objects,e=this._indicesByUUID,n=this._bindings,i=n.length,r=this.nCachedObjects_,o=t.length;for(let a=0,l=arguments.length;a!==l;++a){let c=arguments[a],h=c.uuid,u=e[h];if(u!==void 0)if(delete e[h],u<r){let d=--r,f=t[d],m=--o,x=t[m];e[f.uuid]=u,t[u]=f,e[x.uuid]=d,t[d]=x,t.pop();for(let g=0,p=i;g!==p;++g){let y=n[g],_=y[d],v=y[m];y[u]=_,y[d]=v,y.pop()}}else{let d=--o,f=t[d];d>0&&(e[f.uuid]=u),t[u]=f,t.pop();for(let m=0,x=i;m!==x;++m){let g=n[m];g[u]=g[d],g.pop()}}}this.nCachedObjects_=r}subscribe_(t,e){let n=this._bindingsIndicesByPath,i=n[t],r=this._bindings;if(i!==void 0)return r[i];let o=this._paths,a=this._parsedPaths,l=this._objects,c=l.length,h=this.nCachedObjects_,u=new Array(c);i=r.length,n[t]=i,o.push(t),a.push(e),r.push(u);for(let d=h,f=l.length;d!==f;++d){let m=l[d];u[d]=new Se(m,t,e)}return u}unsubscribe_(t){let e=this._bindingsIndicesByPath,n=e[t];if(n!==void 0){let i=this._paths,r=this._parsedPaths,o=this._bindings,a=o.length-1,l=o[a],c=t[a];e[c]=n,o[n]=l,o.pop(),r[n]=r[a],r.pop(),i[n]=i[a],i.pop()}}},xh=class{constructor(t,e,n=null,i=e.blendMode){this._mixer=t,this._clip=e,this._localRoot=n,this.blendMode=i;let r=e.tracks,o=r.length,a=new Array(o),l={endingStart:qs,endingEnd:qs};for(let c=0;c!==o;++c){let h=r[c].createInterpolant(null);a[c]=h,h.settings=l}this._interpolantSettings=l,this._interpolants=a,this._propertyBindings=new Array(o),this._cacheIndex=null,this._byClipCacheIndex=null,this._timeScaleInterpolant=null,this._weightInterpolant=null,this.loop=$0,this._loopCount=-1,this._startTime=null,this.time=0,this.timeScale=1,this._effectiveTimeScale=1,this.weight=1,this._effectiveWeight=1,this.repetitions=1/0,this.paused=!1,this.enabled=!0,this.clampWhenFinished=!1,this.zeroSlopeAtStart=!0,this.zeroSlopeAtEnd=!0}play(){return this._mixer._activateAction(this),this}stop(){return this._mixer._deactivateAction(this),this.reset()}reset(){return this.paused=!1,this.enabled=!0,this.time=0,this._loopCount=-1,this._startTime=null,this.stopFading().stopWarping()}isRunning(){return this.enabled&&!this.paused&&this.timeScale!==0&&this._startTime===null&&this._mixer._isActiveAction(this)}isScheduled(){return this._mixer._isActiveAction(this)}startAt(t){return this._startTime=t,this}setLoop(t,e){return this.loop=t,this.repetitions=e,this}setEffectiveWeight(t){return this.weight=t,this._effectiveWeight=this.enabled?t:0,this.stopFading()}getEffectiveWeight(){return this._effectiveWeight}fadeIn(t){return this._scheduleFading(t,0,1)}fadeOut(t){return this._scheduleFading(t,1,0)}crossFadeFrom(t,e,n){if(t.fadeOut(e),this.fadeIn(e),n){let i=this._clip.duration,r=t._clip.duration,o=r/i,a=i/r;t.warp(1,o,e),this.warp(a,1,e)}return this}crossFadeTo(t,e,n){return t.crossFadeFrom(this,e,n)}stopFading(){let t=this._weightInterpolant;return t!==null&&(this._weightInterpolant=null,this._mixer._takeBackControlInterpolant(t)),this}setEffectiveTimeScale(t){return this.timeScale=t,this._effectiveTimeScale=this.paused?0:t,this.stopWarping()}getEffectiveTimeScale(){return this._effectiveTimeScale}setDuration(t){return this.timeScale=this._clip.duration/t,this.stopWarping()}syncWith(t){return this.time=t.time,this.timeScale=t.timeScale,this.stopWarping()}halt(t){return this.warp(this._effectiveTimeScale,0,t)}warp(t,e,n){let i=this._mixer,r=i.time,o=this.timeScale,a=this._timeScaleInterpolant;a===null&&(a=i._lendControlInterpolant(),this._timeScaleInterpolant=a);let l=a.parameterPositions,c=a.sampleValues;return l[0]=r,l[1]=r+n,c[0]=t/o,c[1]=e/o,this}stopWarping(){let t=this._timeScaleInterpolant;return t!==null&&(this._timeScaleInterpolant=null,this._mixer._takeBackControlInterpolant(t)),this}getMixer(){return this._mixer}getClip(){return this._clip}getRoot(){return this._localRoot||this._mixer._root}_update(t,e,n,i){if(!this.enabled){this._updateWeight(t);return}let r=this._startTime;if(r!==null){let l=(t-r)*n;l<0||n===0?e=0:(this._startTime=null,e=n*l)}e*=this._updateTimeScale(t);let o=this._updateTime(e),a=this._updateWeight(t);if(a>0){let l=this._interpolants,c=this._propertyBindings;switch(this.blendMode){case Mf:for(let h=0,u=l.length;h!==u;++h)l[h].evaluate(o),c[h].accumulateAdditive(a);break;case Ih:default:for(let h=0,u=l.length;h!==u;++h)l[h].evaluate(o),c[h].accumulate(i,a)}}}_updateWeight(t){let e=0;if(this.enabled){e=this.weight;let n=this._weightInterpolant;if(n!==null){let i=n.evaluate(t)[0];e*=i,t>n.parameterPositions[1]&&(this.stopFading(),i===0&&(this.enabled=!1))}}return this._effectiveWeight=e,e}_updateTimeScale(t){let e=0;if(!this.paused){e=this.timeScale;let n=this._timeScaleInterpolant;if(n!==null){let i=n.evaluate(t)[0];e*=i,t>n.parameterPositions[1]&&(this.stopWarping(),e===0?this.paused=!0:this.timeScale=e)}}return this._effectiveTimeScale=e,e}_updateTime(t){let e=this._clip.duration,n=this.loop,i=this.time+t,r=this._loopCount,o=n===tm;if(t===0)return r===-1?i:o&&(r&1)===1?e-i:i;if(n===Q0){r===-1&&(this._loopCount=0,this._setEndings(!0,!0,!1));t:{if(i>=e)i=e;else if(i<0)i=0;else{this.time=i;break t}this.clampWhenFinished?this.paused=!0:this.enabled=!1,this.time=i,this._mixer.dispatchEvent({type:"finished",action:this,direction:t<0?-1:1})}}else{if(r===-1&&(t>=0?(r=0,this._setEndings(!0,this.repetitions===0,o)):this._setEndings(this.repetitions===0,!0,o)),i>=e||i<0){let a=Math.floor(i/e);i-=e*a,r+=Math.abs(a);let l=this.repetitions-r;if(l<=0)this.clampWhenFinished?this.paused=!0:this.enabled=!1,i=t>0?e:0,this.time=i,this._mixer.dispatchEvent({type:"finished",action:this,direction:t>0?1:-1});else{if(l===1){let c=t<0;this._setEndings(c,!c,o)}else this._setEndings(!1,!1,o);this._loopCount=r,this.time=i,this._mixer.dispatchEvent({type:"loop",action:this,loopDelta:a})}}else this.time=i;if(o&&(r&1)===1)return e-i}return i}_setEndings(t,e,n){let i=this._interpolantSettings;n?(i.endingStart=Zs,i.endingEnd=Zs):(t?i.endingStart=this.zeroSlopeAtStart?Zs:qs:i.endingStart=ra,e?i.endingEnd=this.zeroSlopeAtEnd?Zs:qs:i.endingEnd=ra)}_scheduleFading(t,e,n){let i=this._mixer,r=i.time,o=this._weightInterpolant;o===null&&(o=i._lendControlInterpolant(),this._weightInterpolant=o);let a=o.parameterPositions,l=o.sampleValues;return a[0]=r,l[0]=e,a[1]=r+t,l[1]=n,this}},kb=new Float32Array(1),Fd=class extends Jn{constructor(t){super(),this._root=t,this._initMemoryManager(),this._accuIndex=0,this.time=0,this.timeScale=1}_bindAction(t,e){let n=t._localRoot||this._root,i=t._clip.tracks,r=i.length,o=t._propertyBindings,a=t._interpolants,l=n.uuid,c=this._bindingsByRootAndName,h=c[l];h===void 0&&(h={},c[l]=h);for(let u=0;u!==r;++u){let d=i[u],f=d.name,m=h[f];if(m!==void 0)++m.referenceCount,o[u]=m;else{if(m=o[u],m!==void 0){m._cacheIndex===null&&(++m.referenceCount,this._addInactiveBinding(m,l,f));continue}let x=e&&e._propertyBindings[u].binding.parsedPath;m=new gh(Se.create(n,f,x),d.ValueTypeName,d.getValueSize()),++m.referenceCount,this._addInactiveBinding(m,l,f),o[u]=m}a[u].resultBuffer=m.buffer}}_activateAction(t){if(!this._isActiveAction(t)){if(t._cacheIndex===null){let n=(t._localRoot||this._root).uuid,i=t._clip.uuid,r=this._actionsByClip[i];this._bindAction(t,r&&r.knownActions[0]),this._addInactiveAction(t,i,n)}let e=t._propertyBindings;for(let n=0,i=e.length;n!==i;++n){let r=e[n];r.useCount++===0&&(this._lendBinding(r),r.saveOriginalState())}this._lendAction(t)}}_deactivateAction(t){if(this._isActiveAction(t)){let e=t._propertyBindings;for(let n=0,i=e.length;n!==i;++n){let r=e[n];--r.useCount===0&&(r.restoreOriginalState(),this._takeBackBinding(r))}this._takeBackAction(t)}}_initMemoryManager(){this._actions=[],this._nActiveActions=0,this._actionsByClip={},this._bindings=[],this._nActiveBindings=0,this._bindingsByRootAndName={},this._controlInterpolants=[],this._nActiveControlInterpolants=0;let t=this;this.stats={actions:{get total(){return t._actions.length},get inUse(){return t._nActiveActions}},bindings:{get total(){return t._bindings.length},get inUse(){return t._nActiveBindings}},controlInterpolants:{get total(){return t._controlInterpolants.length},get inUse(){return t._nActiveControlInterpolants}}}}_isActiveAction(t){let e=t._cacheIndex;return e!==null&&e<this._nActiveActions}_addInactiveAction(t,e,n){let i=this._actions,r=this._actionsByClip,o=r[e];if(o===void 0)o={knownActions:[t],actionByRoot:{}},t._byClipCacheIndex=0,r[e]=o;else{let a=o.knownActions;t._byClipCacheIndex=a.length,a.push(t)}t._cacheIndex=i.length,i.push(t),o.actionByRoot[n]=t}_removeInactiveAction(t){let e=this._actions,n=e[e.length-1],i=t._cacheIndex;n._cacheIndex=i,e[i]=n,e.pop(),t._cacheIndex=null;let r=t._clip.uuid,o=this._actionsByClip,a=o[r],l=a.knownActions,c=l[l.length-1],h=t._byClipCacheIndex;c._byClipCacheIndex=h,l[h]=c,l.pop(),t._byClipCacheIndex=null;let u=a.actionByRoot,d=(t._localRoot||this._root).uuid;delete u[d],l.length===0&&delete o[r],this._removeInactiveBindingsForAction(t)}_removeInactiveBindingsForAction(t){let e=t._propertyBindings;for(let n=0,i=e.length;n!==i;++n){let r=e[n];--r.referenceCount===0&&this._removeInactiveBinding(r)}}_lendAction(t){let e=this._actions,n=t._cacheIndex,i=this._nActiveActions++,r=e[i];t._cacheIndex=i,e[i]=t,r._cacheIndex=n,e[n]=r}_takeBackAction(t){let e=this._actions,n=t._cacheIndex,i=--this._nActiveActions,r=e[i];t._cacheIndex=i,e[i]=t,r._cacheIndex=n,e[n]=r}_addInactiveBinding(t,e,n){let i=this._bindingsByRootAndName,r=this._bindings,o=i[e];o===void 0&&(o={},i[e]=o),o[n]=t,t._cacheIndex=r.length,r.push(t)}_removeInactiveBinding(t){let e=this._bindings,n=t.binding,i=n.rootNode.uuid,r=n.path,o=this._bindingsByRootAndName,a=o[i],l=e[e.length-1],c=t._cacheIndex;l._cacheIndex=c,e[c]=l,e.pop(),delete a[r],Object.keys(a).length===0&&delete o[i]}_lendBinding(t){let e=this._bindings,n=t._cacheIndex,i=this._nActiveBindings++,r=e[i];t._cacheIndex=i,e[i]=t,r._cacheIndex=n,e[n]=r}_takeBackBinding(t){let e=this._bindings,n=t._cacheIndex,i=--this._nActiveBindings,r=e[i];t._cacheIndex=i,e[i]=t,r._cacheIndex=n,e[n]=r}_lendControlInterpolant(){let t=this._controlInterpolants,e=this._nActiveControlInterpolants++,n=t[e];return n===void 0&&(n=new Aa(new Float32Array(2),new Float32Array(2),1,kb),n.__cacheIndex=e,t[e]=n),n}_takeBackControlInterpolant(t){let e=this._controlInterpolants,n=t.__cacheIndex,i=--this._nActiveControlInterpolants,r=e[i];t.__cacheIndex=i,e[i]=t,r.__cacheIndex=n,e[n]=r}clipAction(t,e,n){let i=e||this._root,r=i.uuid,o=typeof t=="string"?dr.findByName(i,t):t,a=o!==null?o.uuid:t,l=this._actionsByClip[a],c=null;if(n===void 0&&(o!==null?n=o.blendMode:n=Ih),l!==void 0){let u=l.actionByRoot[r];if(u!==void 0&&u.blendMode===n)return u;c=l.knownActions[0],o===null&&(o=c._clip)}if(o===null)return null;let h=new xh(this,o,e,n);return this._bindAction(h,c),this._addInactiveAction(h,a,r),h}existingAction(t,e){let n=e||this._root,i=n.uuid,r=typeof t=="string"?dr.findByName(n,t):t,o=r?r.uuid:t,a=this._actionsByClip[o];return a!==void 0&&a.actionByRoot[i]||null}stopAllAction(){let t=this._actions,e=this._nActiveActions;for(let n=e-1;n>=0;--n)t[n].stop();return this}update(t){t*=this.timeScale;let e=this._actions,n=this._nActiveActions,i=this.time+=t,r=Math.sign(t),o=this._accuIndex^=1;for(let c=0;c!==n;++c)e[c]._update(i,t,r,o);let a=this._bindings,l=this._nActiveBindings;for(let c=0;c!==l;++c)a[c].apply(o);return this}setTime(t){this.time=0;for(let e=0;e<this._actions.length;e++)this._actions[e].time=0;return this.update(t)}getRoot(){return this._root}uncacheClip(t){let e=this._actions,n=t.uuid,i=this._actionsByClip,r=i[n];if(r!==void 0){let o=r.knownActions;for(let a=0,l=o.length;a!==l;++a){let c=o[a];this._deactivateAction(c);let h=c._cacheIndex,u=e[e.length-1];c._cacheIndex=null,c._byClipCacheIndex=null,u._cacheIndex=h,e[h]=u,e.pop(),this._removeInactiveBindingsForAction(c)}delete i[n]}}uncacheRoot(t){let e=t.uuid,n=this._actionsByClip;for(let o in n){let a=n[o].actionByRoot,l=a[e];l!==void 0&&(this._deactivateAction(l),this._removeInactiveAction(l))}let i=this._bindingsByRootAndName,r=i[e];if(r!==void 0)for(let o in r){let a=r[o];a.restoreOriginalState(),this._removeInactiveBinding(a)}}uncacheAction(t,e){let n=this.existingAction(t,e);n!==null&&(this._deactivateAction(n),this._removeInactiveAction(n))}},Bd=class s{constructor(t){this.value=t}clone(){return new s(this.value.clone===void 0?this.value:this.value.clone())}},Hb=0,zd=class extends Jn{constructor(){super(),this.isUniformsGroup=!0,Object.defineProperty(this,"id",{value:Hb++}),this.name="",this.usage=oa,this.uniforms=[]}add(t){return this.uniforms.push(t),this}remove(t){let e=this.uniforms.indexOf(t);return e!==-1&&this.uniforms.splice(e,1),this}setName(t){return this.name=t,this}setUsage(t){return this.usage=t,this}dispose(){return this.dispatchEvent({type:"dispose"}),this}copy(t){this.name=t.name,this.usage=t.usage;let e=t.uniforms;this.uniforms.length=0;for(let n=0,i=e.length;n<i;n++){let r=Array.isArray(e[n])?e[n]:[e[n]];for(let o=0;o<r.length;o++)this.uniforms.push(r[o].clone())}return this}clone(){return new this.constructor().copy(this)}},kd=class extends sr{constructor(t,e,n=1){super(t,e),this.isInstancedInterleavedBuffer=!0,this.meshPerAttribute=n}copy(t){return super.copy(t),this.meshPerAttribute=t.meshPerAttribute,this}clone(t){let e=super.clone(t);return e.meshPerAttribute=this.meshPerAttribute,e}toJSON(t){let e=super.toJSON(t);return e.isInstancedInterleavedBuffer=!0,e.meshPerAttribute=this.meshPerAttribute,e}},Hd=class{constructor(t,e,n,i,r){this.isGLBufferAttribute=!0,this.name="",this.buffer=t,this.type=e,this.itemSize=n,this.elementSize=i,this.count=r,this.version=0}set needsUpdate(t){t===!0&&this.version++}setBuffer(t){return this.buffer=t,this}setType(t,e){return this.type=t,this.elementSize=e,this}setItemSize(t){return this.itemSize=t,this}setCount(t){return this.count=t,this}},S0=new Xt,Vd=class{constructor(t,e,n=0,i=1/0){this.ray=new gi(t,e),this.near=n,this.far=i,this.camera=null,this.layers=new Kr,this.params={Mesh:{},Line:{threshold:1},LOD:{},Points:{threshold:1},Sprite:{}}}set(t,e){this.ray.set(t,e)}setFromCamera(t,e){e.isPerspectiveCamera?(this.ray.origin.setFromMatrixPosition(e.matrixWorld),this.ray.direction.set(t.x,t.y,.5).unproject(e).sub(this.ray.origin).normalize(),this.camera=e):e.isOrthographicCamera?(this.ray.origin.set(t.x,t.y,(e.near+e.far)/(e.near-e.far)).unproject(e),this.ray.direction.set(0,0,-1).transformDirection(e.matrixWorld),this.camera=e):console.error("THREE.Raycaster: Unsupported camera type: "+e.type)}setFromXRController(t){return S0.identity().extractRotation(t.matrixWorld),this.ray.origin.setFromMatrixPosition(t.matrixWorld),this.ray.direction.set(0,0,-1).applyMatrix4(S0),this}intersectObject(t,e=!0,n=[]){return Gd(t,this,n,e),n.sort(E0),n}intersectObjects(t,e=!0,n=[]){for(let i=0,r=t.length;i<r;i++)Gd(t[i],this,n,e);return n.sort(E0),n}};function E0(s,t){return s.distance-t.distance}function Gd(s,t,e,n){let i=!0;if(s.layers.test(t.layers)&&s.raycast(t,e)===!1&&(i=!1),i===!0&&n===!0){let r=s.children;for(let o=0,a=r.length;o<a;o++)Gd(r[o],t,e,!0)}}var oo=class{constructor(t=1,e=0,n=0){return this.radius=t,this.phi=e,this.theta=n,this}set(t,e,n){return this.radius=t,this.phi=e,this.theta=n,this}copy(t){return this.radius=t.radius,this.phi=t.phi,this.theta=t.theta,this}makeSafe(){return this.phi=Math.max(1e-6,Math.min(Math.PI-1e-6,this.phi)),this}setFromVector3(t){return this.setFromCartesianCoords(t.x,t.y,t.z)}setFromCartesianCoords(t,e,n){return this.radius=Math.sqrt(t*t+e*e+n*n),this.radius===0?(this.theta=0,this.phi=0):(this.theta=Math.atan2(t,n),this.phi=Math.acos(He(e/this.radius,-1,1))),this}clone(){return new this.constructor().copy(this)}},Wd=class{constructor(t=1,e=0,n=0){return this.radius=t,this.theta=e,this.y=n,this}set(t,e,n){return this.radius=t,this.theta=e,this.y=n,this}copy(t){return this.radius=t.radius,this.theta=t.theta,this.y=t.y,this}setFromVector3(t){return this.setFromCartesianCoords(t.x,t.y,t.z)}setFromCartesianCoords(t,e,n){return this.radius=Math.sqrt(t*t+n*n),this.theta=Math.atan2(t,n),this.y=e,this}clone(){return new this.constructor().copy(this)}},Xd=class s{constructor(t,e,n,i){s.prototype.isMatrix2=!0,this.elements=[1,0,0,1],t!==void 0&&this.set(t,e,n,i)}identity(){return this.set(1,0,0,1),this}fromArray(t,e=0){for(let n=0;n<4;n++)this.elements[n]=t[n+e];return this}set(t,e,n,i){let r=this.elements;return r[0]=t,r[2]=e,r[1]=n,r[3]=i,this}},T0=new nt,Yd=class{constructor(t=new nt(1/0,1/0),e=new nt(-1/0,-1/0)){this.isBox2=!0,this.min=t,this.max=e}set(t,e){return this.min.copy(t),this.max.copy(e),this}setFromPoints(t){this.makeEmpty();for(let e=0,n=t.length;e<n;e++)this.expandByPoint(t[e]);return this}setFromCenterAndSize(t,e){let n=T0.copy(e).multiplyScalar(.5);return this.min.copy(t).sub(n),this.max.copy(t).add(n),this}clone(){return new this.constructor().copy(this)}copy(t){return this.min.copy(t.min),this.max.copy(t.max),this}makeEmpty(){return this.min.x=this.min.y=1/0,this.max.x=this.max.y=-1/0,this}isEmpty(){return this.max.x<this.min.x||this.max.y<this.min.y}getCenter(t){return this.isEmpty()?t.set(0,0):t.addVectors(this.min,this.max).multiplyScalar(.5)}getSize(t){return this.isEmpty()?t.set(0,0):t.subVectors(this.max,this.min)}expandByPoint(t){return this.min.min(t),this.max.max(t),this}expandByVector(t){return this.min.sub(t),this.max.add(t),this}expandByScalar(t){return this.min.addScalar(-t),this.max.addScalar(t),this}containsPoint(t){return t.x>=this.min.x&&t.x<=this.max.x&&t.y>=this.min.y&&t.y<=this.max.y}containsBox(t){return this.min.x<=t.min.x&&t.max.x<=this.max.x&&this.min.y<=t.min.y&&t.max.y<=this.max.y}getParameter(t,e){return e.set((t.x-this.min.x)/(this.max.x-this.min.x),(t.y-this.min.y)/(this.max.y-this.min.y))}intersectsBox(t){return t.max.x>=this.min.x&&t.min.x<=this.max.x&&t.max.y>=this.min.y&&t.min.y<=this.max.y}clampPoint(t,e){return e.copy(t).clamp(this.min,this.max)}distanceToPoint(t){return this.clampPoint(t,T0).distanceTo(t)}intersect(t){return this.min.max(t.min),this.max.min(t.max),this.isEmpty()&&this.makeEmpty(),this}union(t){return this.min.min(t.min),this.max.max(t.max),this}translate(t){return this.min.add(t),this.max.add(t),this}equals(t){return t.min.equals(this.min)&&t.max.equals(this.max)}},w0=new w,Ol=new w,qd=class{constructor(t=new w,e=new w){this.start=t,this.end=e}set(t,e){return this.start.copy(t),this.end.copy(e),this}copy(t){return this.start.copy(t.start),this.end.copy(t.end),this}getCenter(t){return t.addVectors(this.start,this.end).multiplyScalar(.5)}delta(t){return t.subVectors(this.end,this.start)}distanceSq(){return this.start.distanceToSquared(this.end)}distance(){return this.start.distanceTo(this.end)}at(t,e){return this.delta(e).multiplyScalar(t).add(this.start)}closestPointToPointParameter(t,e){w0.subVectors(t,this.start),Ol.subVectors(this.end,this.start);let n=Ol.dot(Ol),r=Ol.dot(w0)/n;return e&&(r=He(r,0,1)),r}closestPointToPoint(t,e,n){let i=this.closestPointToPointParameter(t,e);return this.delta(n).multiplyScalar(i).add(this.start)}applyMatrix4(t){return this.start.applyMatrix4(t),this.end.applyMatrix4(t),this}equals(t){return t.start.equals(this.start)&&t.end.equals(this.end)}clone(){return new this.constructor().copy(this)}},A0=new w,Zd=class extends ye{constructor(t,e){super(),this.light=t,this.matrixAutoUpdate=!1,this.color=e,this.type="SpotLightHelper";let n=new $t,i=[0,0,0,0,0,1,0,0,0,1,0,1,0,0,0,-1,0,1,0,0,0,0,1,1,0,0,0,0,-1,1];for(let o=0,a=1,l=32;o<l;o++,a++){let c=o/l*Math.PI*2,h=a/l*Math.PI*2;i.push(Math.cos(c),Math.sin(c),1,Math.cos(h),Math.sin(h),1)}n.setAttribute("position",new kt(i,3));let r=new dn({fog:!1,toneMapped:!1});this.cone=new Kn(n,r),this.add(this.cone),this.update()}dispose(){this.cone.geometry.dispose(),this.cone.material.dispose()}update(){this.light.updateWorldMatrix(!0,!1),this.light.target.updateWorldMatrix(!0,!1),this.parent?(this.parent.updateWorldMatrix(!0),this.matrix.copy(this.parent.matrixWorld).invert().multiply(this.light.matrixWorld)):this.matrix.copy(this.light.matrixWorld),this.matrixWorld.copy(this.light.matrixWorld);let t=this.light.distance?this.light.distance:1e3,e=t*Math.tan(this.light.angle);this.cone.scale.set(e,e,t),A0.setFromMatrixPosition(this.light.target.matrixWorld),this.cone.lookAt(A0),this.color!==void 0?this.cone.material.color.set(this.color):this.cone.material.color.copy(this.light.color)}},gs=new w,Fl=new Xt,zu=new Xt,Jd=class extends Kn{constructor(t){let e=Im(t),n=new $t,i=[],r=[],o=new Mt(0,0,1),a=new Mt(0,1,0);for(let c=0;c<e.length;c++){let h=e[c];h.parent&&h.parent.isBone&&(i.push(0,0,0),i.push(0,0,0),r.push(o.r,o.g,o.b),r.push(a.r,a.g,a.b))}n.setAttribute("position",new kt(i,3)),n.setAttribute("color",new kt(r,3));let l=new dn({vertexColors:!0,depthTest:!1,depthWrite:!1,toneMapped:!1,transparent:!0});super(n,l),this.isSkeletonHelper=!0,this.type="SkeletonHelper",this.root=t,this.bones=e,this.matrix=t.matrixWorld,this.matrixAutoUpdate=!1}updateMatrixWorld(t){let e=this.bones,n=this.geometry,i=n.getAttribute("position");zu.copy(this.root.matrixWorld).invert();for(let r=0,o=0;r<e.length;r++){let a=e[r];a.parent&&a.parent.isBone&&(Fl.multiplyMatrices(zu,a.matrixWorld),gs.setFromMatrixPosition(Fl),i.setXYZ(o,gs.x,gs.y,gs.z),Fl.multiplyMatrices(zu,a.parent.matrixWorld),gs.setFromMatrixPosition(Fl),i.setXYZ(o+1,gs.x,gs.y,gs.z),o+=2)}n.getAttribute("position").needsUpdate=!0,super.updateMatrixWorld(t)}dispose(){this.geometry.dispose(),this.material.dispose()}};function Im(s){let t=[];s.isBone===!0&&t.push(s);for(let e=0;e<s.children.length;e++)t.push.apply(t,Im(s.children[e]));return t}var Kd=class extends zt{constructor(t,e,n){let i=new Be(e,4,2),r=new de({wireframe:!0,fog:!1,toneMapped:!1});super(i,r),this.light=t,this.color=n,this.type="PointLightHelper",this.matrix=this.light.matrixWorld,this.matrixAutoUpdate=!1,this.update()}dispose(){this.geometry.dispose(),this.material.dispose()}update(){this.light.updateWorldMatrix(!0,!1),this.color!==void 0?this.material.color.set(this.color):this.material.color.copy(this.light.color)}},Vb=new w,R0=new Mt,C0=new Mt,jd=class extends ye{constructor(t,e,n){super(),this.light=t,this.matrix=t.matrixWorld,this.matrixAutoUpdate=!1,this.color=n,this.type="HemisphereLightHelper";let i=new wa(e);i.rotateY(Math.PI*.5),this.material=new de({wireframe:!0,fog:!1,toneMapped:!1}),this.color===void 0&&(this.material.vertexColors=!0);let r=i.getAttribute("position"),o=new Float32Array(r.count*3);i.setAttribute("color",new pe(o,3)),this.add(new zt(i,this.material)),this.update()}dispose(){this.children[0].geometry.dispose(),this.children[0].material.dispose()}update(){let t=this.children[0];if(this.color!==void 0)this.material.color.set(this.color);else{let e=t.geometry.getAttribute("color");R0.copy(this.light.color),C0.copy(this.light.groundColor);for(let n=0,i=e.count;n<i;n++){let r=n<i/2?R0:C0;e.setXYZ(n,r.r,r.g,r.b)}e.needsUpdate=!0}this.light.updateWorldMatrix(!0,!1),t.lookAt(Vb.setFromMatrixPosition(this.light.matrixWorld).negate())}},Qd=class extends Kn{constructor(t=10,e=10,n=4473924,i=8947848){n=new Mt(n),i=new Mt(i);let r=e/2,o=t/e,a=t/2,l=[],c=[];for(let d=0,f=0,m=-a;d<=e;d++,m+=o){l.push(-a,0,m,a,0,m),l.push(m,0,-a,m,0,a);let x=d===r?n:i;x.toArray(c,f),f+=3,x.toArray(c,f),f+=3,x.toArray(c,f),f+=3,x.toArray(c,f),f+=3}let h=new $t;h.setAttribute("position",new kt(l,3)),h.setAttribute("color",new kt(c,3));let u=new dn({vertexColors:!0,toneMapped:!1});super(h,u),this.type="GridHelper"}dispose(){this.geometry.dispose(),this.material.dispose()}},$d=class extends Kn{constructor(t=10,e=16,n=8,i=64,r=4473924,o=8947848){r=new Mt(r),o=new Mt(o);let a=[],l=[];if(e>1)for(let u=0;u<e;u++){let d=u/e*(Math.PI*2),f=Math.sin(d)*t,m=Math.cos(d)*t;a.push(0,0,0),a.push(f,0,m);let x=u&1?r:o;l.push(x.r,x.g,x.b),l.push(x.r,x.g,x.b)}for(let u=0;u<n;u++){let d=u&1?r:o,f=t-t/n*u;for(let m=0;m<i;m++){let x=m/i*(Math.PI*2),g=Math.sin(x)*f,p=Math.cos(x)*f;a.push(g,0,p),l.push(d.r,d.g,d.b),x=(m+1)/i*(Math.PI*2),g=Math.sin(x)*f,p=Math.cos(x)*f,a.push(g,0,p),l.push(d.r,d.g,d.b)}}let c=new $t;c.setAttribute("position",new kt(a,3)),c.setAttribute("color",new kt(l,3));let h=new dn({vertexColors:!0,toneMapped:!1});super(c,h),this.type="PolarGridHelper"}dispose(){this.geometry.dispose(),this.material.dispose()}},P0=new w,Bl=new w,I0=new w,tf=class extends ye{constructor(t,e,n){super(),this.light=t,this.matrix=t.matrixWorld,this.matrixAutoUpdate=!1,this.color=n,this.type="DirectionalLightHelper",e===void 0&&(e=1);let i=new $t;i.setAttribute("position",new kt([-e,e,0,e,e,0,e,-e,0,-e,-e,0,-e,e,0],3));let r=new dn({fog:!1,toneMapped:!1});this.lightPlane=new _i(i,r),this.add(this.lightPlane),i=new $t,i.setAttribute("position",new kt([0,0,0,0,0,1],3)),this.targetLine=new _i(i,r),this.add(this.targetLine),this.update()}dispose(){this.lightPlane.geometry.dispose(),this.lightPlane.material.dispose(),this.targetLine.geometry.dispose(),this.targetLine.material.dispose()}update(){this.light.updateWorldMatrix(!0,!1),this.light.target.updateWorldMatrix(!0,!1),P0.setFromMatrixPosition(this.light.matrixWorld),Bl.setFromMatrixPosition(this.light.target.matrixWorld),I0.subVectors(Bl,P0),this.lightPlane.lookAt(Bl),this.color!==void 0?(this.lightPlane.material.color.set(this.color),this.targetLine.material.color.set(this.color)):(this.lightPlane.material.color.copy(this.light.color),this.targetLine.material.color.copy(this.light.color)),this.targetLine.lookAt(Bl),this.targetLine.scale.z=I0.length()}},zl=new w,ze=new Qr,ef=class extends Kn{constructor(t){let e=new $t,n=new dn({color:16777215,vertexColors:!0,toneMapped:!1}),i=[],r=[],o={};a("n1","n2"),a("n2","n4"),a("n4","n3"),a("n3","n1"),a("f1","f2"),a("f2","f4"),a("f4","f3"),a("f3","f1"),a("n1","f1"),a("n2","f2"),a("n3","f3"),a("n4","f4"),a("p","n1"),a("p","n2"),a("p","n3"),a("p","n4"),a("u1","u2"),a("u2","u3"),a("u3","u1"),a("c","t"),a("p","c"),a("cn1","cn2"),a("cn3","cn4"),a("cf1","cf2"),a("cf3","cf4");function a(m,x){l(m),l(x)}function l(m){i.push(0,0,0),r.push(0,0,0),o[m]===void 0&&(o[m]=[]),o[m].push(i.length/3-1)}e.setAttribute("position",new kt(i,3)),e.setAttribute("color",new kt(r,3)),super(e,n),this.type="CameraHelper",this.camera=t,this.camera.updateProjectionMatrix&&this.camera.updateProjectionMatrix(),this.matrix=t.matrixWorld,this.matrixAutoUpdate=!1,this.pointMap=o,this.update();let c=new Mt(16755200),h=new Mt(16711680),u=new Mt(43775),d=new Mt(16777215),f=new Mt(3355443);this.setColors(c,h,u,d,f)}setColors(t,e,n,i,r){let a=this.geometry.getAttribute("color");a.setXYZ(0,t.r,t.g,t.b),a.setXYZ(1,t.r,t.g,t.b),a.setXYZ(2,t.r,t.g,t.b),a.setXYZ(3,t.r,t.g,t.b),a.setXYZ(4,t.r,t.g,t.b),a.setXYZ(5,t.r,t.g,t.b),a.setXYZ(6,t.r,t.g,t.b),a.setXYZ(7,t.r,t.g,t.b),a.setXYZ(8,t.r,t.g,t.b),a.setXYZ(9,t.r,t.g,t.b),a.setXYZ(10,t.r,t.g,t.b),a.setXYZ(11,t.r,t.g,t.b),a.setXYZ(12,t.r,t.g,t.b),a.setXYZ(13,t.r,t.g,t.b),a.setXYZ(14,t.r,t.g,t.b),a.setXYZ(15,t.r,t.g,t.b),a.setXYZ(16,t.r,t.g,t.b),a.setXYZ(17,t.r,t.g,t.b),a.setXYZ(18,t.r,t.g,t.b),a.setXYZ(19,t.r,t.g,t.b),a.setXYZ(20,t.r,t.g,t.b),a.setXYZ(21,t.r,t.g,t.b),a.setXYZ(22,t.r,t.g,t.b),a.setXYZ(23,t.r,t.g,t.b),a.setXYZ(24,e.r,e.g,e.b),a.setXYZ(25,e.r,e.g,e.b),a.setXYZ(26,e.r,e.g,e.b),a.setXYZ(27,e.r,e.g,e.b),a.setXYZ(28,e.r,e.g,e.b),a.setXYZ(29,e.r,e.g,e.b),a.setXYZ(30,e.r,e.g,e.b),a.setXYZ(31,e.r,e.g,e.b),a.setXYZ(32,n.r,n.g,n.b),a.setXYZ(33,n.r,n.g,n.b),a.setXYZ(34,n.r,n.g,n.b),a.setXYZ(35,n.r,n.g,n.b),a.setXYZ(36,n.r,n.g,n.b),a.setXYZ(37,n.r,n.g,n.b),a.setXYZ(38,i.r,i.g,i.b),a.setXYZ(39,i.r,i.g,i.b),a.setXYZ(40,r.r,r.g,r.b),a.setXYZ(41,r.r,r.g,r.b),a.setXYZ(42,r.r,r.g,r.b),a.setXYZ(43,r.r,r.g,r.b),a.setXYZ(44,r.r,r.g,r.b),a.setXYZ(45,r.r,r.g,r.b),a.setXYZ(46,r.r,r.g,r.b),a.setXYZ(47,r.r,r.g,r.b),a.setXYZ(48,r.r,r.g,r.b),a.setXYZ(49,r.r,r.g,r.b),a.needsUpdate=!0}update(){let t=this.geometry,e=this.pointMap,n=1,i=1;ze.projectionMatrixInverse.copy(this.camera.projectionMatrixInverse),Ge("c",e,t,ze,0,0,-1),Ge("t",e,t,ze,0,0,1),Ge("n1",e,t,ze,-n,-i,-1),Ge("n2",e,t,ze,n,-i,-1),Ge("n3",e,t,ze,-n,i,-1),Ge("n4",e,t,ze,n,i,-1),Ge("f1",e,t,ze,-n,-i,1),Ge("f2",e,t,ze,n,-i,1),Ge("f3",e,t,ze,-n,i,1),Ge("f4",e,t,ze,n,i,1),Ge("u1",e,t,ze,n*.7,i*1.1,-1),Ge("u2",e,t,ze,-n*.7,i*1.1,-1),Ge("u3",e,t,ze,0,i*2,-1),Ge("cf1",e,t,ze,-n,0,1),Ge("cf2",e,t,ze,n,0,1),Ge("cf3",e,t,ze,0,-i,1),Ge("cf4",e,t,ze,0,i,1),Ge("cn1",e,t,ze,-n,0,-1),Ge("cn2",e,t,ze,n,0,-1),Ge("cn3",e,t,ze,0,-i,-1),Ge("cn4",e,t,ze,0,i,-1),t.getAttribute("position").needsUpdate=!0}dispose(){this.geometry.dispose(),this.material.dispose()}};function Ge(s,t,e,n,i,r,o){zl.set(i,r,o).unproject(n);let a=t[s];if(a!==void 0){let l=e.getAttribute("position");for(let c=0,h=a.length;c<h;c++)l.setXYZ(a[c],zl.x,zl.y,zl.z)}}var kl=new un,nf=class extends Kn{constructor(t,e=16776960){let n=new Uint16Array([0,1,1,2,2,3,3,0,4,5,5,6,6,7,7,4,0,4,1,5,2,6,3,7]),i=new Float32Array(24),r=new $t;r.setIndex(new pe(n,1)),r.setAttribute("position",new pe(i,3)),super(r,new dn({color:e,toneMapped:!1})),this.object=t,this.type="BoxHelper",this.matrixAutoUpdate=!1,this.update()}update(t){if(t!==void 0&&console.warn("THREE.BoxHelper: .update() has no longer arguments."),this.object!==void 0&&kl.setFromObject(this.object),kl.isEmpty())return;let e=kl.min,n=kl.max,i=this.geometry.attributes.position,r=i.array;r[0]=n.x,r[1]=n.y,r[2]=n.z,r[3]=e.x,r[4]=n.y,r[5]=n.z,r[6]=e.x,r[7]=e.y,r[8]=n.z,r[9]=n.x,r[10]=e.y,r[11]=n.z,r[12]=n.x,r[13]=n.y,r[14]=e.z,r[15]=e.x,r[16]=n.y,r[17]=e.z,r[18]=e.x,r[19]=e.y,r[20]=e.z,r[21]=n.x,r[22]=e.y,r[23]=e.z,i.needsUpdate=!0,this.geometry.computeBoundingSphere()}setFromObject(t){return this.object=t,this.update(),this}copy(t,e){return super.copy(t,e),this.object=t.object,this}dispose(){this.geometry.dispose(),this.material.dispose()}},sf=class extends Kn{constructor(t,e=16776960){let n=new Uint16Array([0,1,1,2,2,3,3,0,4,5,5,6,6,7,7,4,0,4,1,5,2,6,3,7]),i=[1,1,1,-1,1,1,-1,-1,1,1,-1,1,1,1,-1,-1,1,-1,-1,-1,-1,1,-1,-1],r=new $t;r.setIndex(new pe(n,1)),r.setAttribute("position",new kt(i,3)),super(r,new dn({color:e,toneMapped:!1})),this.box=t,this.type="Box3Helper",this.geometry.computeBoundingSphere()}updateMatrixWorld(t){let e=this.box;e.isEmpty()||(e.getCenter(this.position),e.getSize(this.scale),this.scale.multiplyScalar(.5),super.updateMatrixWorld(t))}dispose(){this.geometry.dispose(),this.material.dispose()}},rf=class extends _i{constructor(t,e=1,n=16776960){let i=n,r=[1,-1,0,-1,1,0,-1,-1,0,1,1,0,-1,1,0,-1,-1,0,1,-1,0,1,1,0],o=new $t;o.setAttribute("position",new kt(r,3)),o.computeBoundingSphere(),super(o,new dn({color:i,toneMapped:!1})),this.type="PlaneHelper",this.plane=t,this.size=e;let a=[1,1,0,-1,1,0,-1,-1,0,1,1,0,-1,-1,0,1,-1,0],l=new $t;l.setAttribute("position",new kt(a,3)),l.computeBoundingSphere(),this.add(new zt(l,new de({color:i,opacity:.2,transparent:!0,depthWrite:!1,toneMapped:!1})))}updateMatrixWorld(t){this.position.set(0,0,0),this.scale.set(.5*this.size,.5*this.size,1),this.lookAt(this.plane.normal),this.translateZ(-this.plane.constant),super.updateMatrixWorld(t)}dispose(){this.geometry.dispose(),this.material.dispose(),this.children[0].geometry.dispose(),this.children[0].material.dispose()}},D0=new w,Hl,ku,of=class extends ye{constructor(t=new w(0,0,1),e=new w(0,0,0),n=1,i=16776960,r=n*.2,o=r*.2){super(),this.type="ArrowHelper",Hl===void 0&&(Hl=new $t,Hl.setAttribute("position",new kt([0,0,0,0,1,0],3)),ku=new Ne(0,.5,1,5,1),ku.translate(0,-.5,0)),this.position.copy(e),this.line=new _i(Hl,new dn({color:i,toneMapped:!1})),this.line.matrixAutoUpdate=!1,this.add(this.line),this.cone=new zt(ku,new de({color:i,toneMapped:!1})),this.cone.matrixAutoUpdate=!1,this.add(this.cone),this.setDirection(t),this.setLength(n,r,o)}setDirection(t){if(t.y>.99999)this.quaternion.set(0,0,0,1);else if(t.y<-.99999)this.quaternion.set(1,0,0,0);else{D0.set(t.z,0,-t.x).normalize();let e=Math.acos(t.y);this.quaternion.setFromAxisAngle(D0,e)}}setLength(t,e=t*.2,n=e*.2){this.line.scale.set(1,Math.max(1e-4,t-e),1),this.line.updateMatrix(),this.cone.scale.set(n,e,n),this.cone.position.y=t,this.cone.updateMatrix()}setColor(t){this.line.material.color.set(t),this.cone.material.color.set(t)}copy(t){return super.copy(t,!1),this.line.copy(t.line),this.cone.copy(t.cone),this}dispose(){this.line.geometry.dispose(),this.line.material.dispose(),this.cone.geometry.dispose(),this.cone.material.dispose()}},af=class extends Kn{constructor(t=1){let e=[0,0,0,t,0,0,0,0,0,0,t,0,0,0,0,0,0,t],n=[1,0,0,1,.6,0,0,1,0,.6,1,0,0,0,1,0,.6,1],i=new $t;i.setAttribute("position",new kt(e,3)),i.setAttribute("color",new kt(n,3));let r=new dn({vertexColors:!0,toneMapped:!1});super(i,r),this.type="AxesHelper"}setColors(t,e,n){let i=new Mt,r=this.geometry.attributes.color.array;return i.set(t),i.toArray(r,0),i.toArray(r,3),i.set(e),i.toArray(r,6),i.toArray(r,9),i.set(n),i.toArray(r,12),i.toArray(r,15),this.geometry.attributes.color.needsUpdate=!0,this}dispose(){this.geometry.dispose(),this.material.dispose()}},lf=class{constructor(){this.type="ShapePath",this.color=new Mt,this.subPaths=[],this.currentPath=null}moveTo(t,e){return this.currentPath=new rr,this.subPaths.push(this.currentPath),this.currentPath.moveTo(t,e),this}lineTo(t,e){return this.currentPath.lineTo(t,e),this}quadraticCurveTo(t,e,n,i){return this.currentPath.quadraticCurveTo(t,e,n,i),this}bezierCurveTo(t,e,n,i,r,o){return this.currentPath.bezierCurveTo(t,e,n,i,r,o),this}splineThru(t){return this.currentPath.splineThru(t),this}toShapes(t){function e(p){let y=[];for(let _=0,v=p.length;_<v;_++){let R=p[_],E=new Qe;E.curves=R.curves,y.push(E)}return y}function n(p,y){let _=y.length,v=!1;for(let R=_-1,E=0;E<_;R=E++){let A=y[R],C=y[E],S=C.x-A.x,M=C.y-A.y;if(Math.abs(M)>Number.EPSILON){if(M<0&&(A=y[E],S=-S,C=y[R],M=-M),p.y<A.y||p.y>C.y)continue;if(p.y===A.y){if(p.x===A.x)return!0}else{let D=M*(p.x-A.x)-S*(p.y-A.y);if(D===0)return!0;if(D<0)continue;v=!v}}else{if(p.y!==A.y)continue;if(C.x<=p.x&&p.x<=A.x||A.x<=p.x&&p.x<=C.x)return!0}}return v}let i=mi.isClockWise,r=this.subPaths;if(r.length===0)return[];let o,a,l,c=[];if(r.length===1)return a=r[0],l=new Qe,l.curves=a.curves,c.push(l),c;let h=!i(r[0].getPoints());h=t?!h:h;let u=[],d=[],f=[],m=0,x;d[m]=void 0,f[m]=[];for(let p=0,y=r.length;p<y;p++)a=r[p],x=a.getPoints(),o=i(x),o=t?!o:o,o?(!h&&d[m]&&m++,d[m]={s:new Qe,p:x},d[m].s.curves=a.curves,h&&m++,f[m]=[]):f[m].push({h:a,p:x[0]});if(!d[0])return e(r);if(d.length>1){let p=!1,y=0;for(let _=0,v=d.length;_<v;_++)u[_]=[];for(let _=0,v=d.length;_<v;_++){let R=f[_];for(let E=0;E<R.length;E++){let A=R[E],C=!0;for(let S=0;S<d.length;S++)n(A.p,d[S].p)&&(_!==S&&y++,C?(C=!1,u[S].push(A)):p=!0);C&&u[_].push(A)}}y>0&&p===!1&&(f=u)}let g;for(let p=0,y=d.length;p<y;p++){l=d[p].s,c.push(l),g=f[p];for(let _=0,v=g.length;_<v;_++)l.holes.push(g[_].h)}return c}},La=class extends Jn{constructor(t,e=null){super(),this.object=t,this.domElement=e,this.enabled=!0,this.state=-1,this.keys={},this.mouseButtons={LEFT:null,MIDDLE:null,RIGHT:null},this.touches={ONE:null,TWO:null}}connect(){}disconnect(){}dispose(){}update(){}},cf=class extends Ue{constructor(t=1,e=1,n=1,i={}){console.warn('THREE.WebGLMultipleRenderTargets has been deprecated and will be removed in r172. Use THREE.WebGLRenderTarget and set the "count" parameter to enable MRT.'),super(t,e,{...i,count:n}),this.isWebGLMultipleRenderTargets=!0}get texture(){return this.textures}};typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("register",{detail:{revision:"170"}}));typeof window<"u"&&(window.__THREE__?console.warn("WARNING: Multiple instances of Three.js being imported."):window.__THREE__="170");var Dm={type:"change"},If={type:"start"},Um={type:"end"},Uh=new gi,Lm=new Yn,Gb=Math.cos(70*Ef.DEG2RAD),rn=new w,Un=2*Math.PI,Ee={NONE:-1,ROTATE:0,DOLLY:1,PAN:2,TOUCH_ROTATE:3,TOUCH_PAN:4,TOUCH_DOLLY_PAN:5,TOUCH_DOLLY_ROTATE:6},Pf=1e-6,Nh=class extends La{constructor(t,e=null){super(t,e),this.state=Ee.NONE,this.enabled=!0,this.target=new w,this.cursor=new w,this.minDistance=0,this.maxDistance=1/0,this.minZoom=0,this.maxZoom=1/0,this.minTargetRadius=0,this.maxTargetRadius=1/0,this.minPolarAngle=0,this.maxPolarAngle=Math.PI,this.minAzimuthAngle=-1/0,this.maxAzimuthAngle=1/0,this.enableDamping=!1,this.dampingFactor=.05,this.enableZoom=!0,this.zoomSpeed=1,this.enableRotate=!0,this.rotateSpeed=1,this.enablePan=!0,this.panSpeed=1,this.screenSpacePanning=!0,this.keyPanSpeed=7,this.zoomToCursor=!1,this.autoRotate=!1,this.autoRotateSpeed=2,this.keys={LEFT:"ArrowLeft",UP:"ArrowUp",RIGHT:"ArrowRight",BOTTOM:"ArrowDown"},this.mouseButtons={LEFT:Ss.ROTATE,MIDDLE:Ss.DOLLY,RIGHT:Ss.PAN},this.touches={ONE:Es.ROTATE,TWO:Es.DOLLY_PAN},this.target0=this.target.clone(),this.position0=this.object.position.clone(),this.zoom0=this.object.zoom,this._domElementKeyEvents=null,this._lastPosition=new w,this._lastQuaternion=new en,this._lastTargetPosition=new w,this._quat=new en().setFromUnitVectors(t.up,new w(0,1,0)),this._quatInverse=this._quat.clone().invert(),this._spherical=new oo,this._sphericalDelta=new oo,this._scale=1,this._panOffset=new w,this._rotateStart=new nt,this._rotateEnd=new nt,this._rotateDelta=new nt,this._panStart=new nt,this._panEnd=new nt,this._panDelta=new nt,this._dollyStart=new nt,this._dollyEnd=new nt,this._dollyDelta=new nt,this._dollyDirection=new w,this._mouse=new nt,this._performCursorZoom=!1,this._pointers=[],this._pointerPositions={},this._controlActive=!1,this._onPointerMove=Xb.bind(this),this._onPointerDown=Wb.bind(this),this._onPointerUp=Yb.bind(this),this._onContextMenu=$b.bind(this),this._onMouseWheel=Jb.bind(this),this._onKeyDown=Kb.bind(this),this._onTouchStart=jb.bind(this),this._onTouchMove=Qb.bind(this),this._onMouseDown=qb.bind(this),this._onMouseMove=Zb.bind(this),this._interceptControlDown=tS.bind(this),this._interceptControlUp=eS.bind(this),this.domElement!==null&&this.connect(),this.update()}connect(){this.domElement.addEventListener("pointerdown",this._onPointerDown),this.domElement.addEventListener("pointercancel",this._onPointerUp),this.domElement.addEventListener("contextmenu",this._onContextMenu),this.domElement.addEventListener("wheel",this._onMouseWheel,{passive:!1}),this.domElement.getRootNode().addEventListener("keydown",this._interceptControlDown,{passive:!0,capture:!0}),this.domElement.style.touchAction="none"}disconnect(){this.domElement.removeEventListener("pointerdown",this._onPointerDown),this.domElement.removeEventListener("pointermove",this._onPointerMove),this.domElement.removeEventListener("pointerup",this._onPointerUp),this.domElement.removeEventListener("pointercancel",this._onPointerUp),this.domElement.removeEventListener("wheel",this._onMouseWheel),this.domElement.removeEventListener("contextmenu",this._onContextMenu),this.stopListenToKeyEvents(),this.domElement.getRootNode().removeEventListener("keydown",this._interceptControlDown,{capture:!0}),this.domElement.style.touchAction="auto"}dispose(){this.disconnect()}getPolarAngle(){return this._spherical.phi}getAzimuthalAngle(){return this._spherical.theta}getDistance(){return this.object.position.distanceTo(this.target)}listenToKeyEvents(t){t.addEventListener("keydown",this._onKeyDown),this._domElementKeyEvents=t}stopListenToKeyEvents(){this._domElementKeyEvents!==null&&(this._domElementKeyEvents.removeEventListener("keydown",this._onKeyDown),this._domElementKeyEvents=null)}saveState(){this.target0.copy(this.target),this.position0.copy(this.object.position),this.zoom0=this.object.zoom}reset(){this.target.copy(this.target0),this.object.position.copy(this.position0),this.object.zoom=this.zoom0,this.object.updateProjectionMatrix(),this.dispatchEvent(Dm),this.update(),this.state=Ee.NONE}update(t=null){let e=this.object.position;rn.copy(e).sub(this.target),rn.applyQuaternion(this._quat),this._spherical.setFromVector3(rn),this.autoRotate&&this.state===Ee.NONE&&this._rotateLeft(this._getAutoRotationAngle(t)),this.enableDamping?(this._spherical.theta+=this._sphericalDelta.theta*this.dampingFactor,this._spherical.phi+=this._sphericalDelta.phi*this.dampingFactor):(this._spherical.theta+=this._sphericalDelta.theta,this._spherical.phi+=this._sphericalDelta.phi);let n=this.minAzimuthAngle,i=this.maxAzimuthAngle;isFinite(n)&&isFinite(i)&&(n<-Math.PI?n+=Un:n>Math.PI&&(n-=Un),i<-Math.PI?i+=Un:i>Math.PI&&(i-=Un),n<=i?this._spherical.theta=Math.max(n,Math.min(i,this._spherical.theta)):this._spherical.theta=this._spherical.theta>(n+i)/2?Math.max(n,this._spherical.theta):Math.min(i,this._spherical.theta)),this._spherical.phi=Math.max(this.minPolarAngle,Math.min(this.maxPolarAngle,this._spherical.phi)),this._spherical.makeSafe(),this.enableDamping===!0?this.target.addScaledVector(this._panOffset,this.dampingFactor):this.target.add(this._panOffset),this.target.sub(this.cursor),this.target.clampLength(this.minTargetRadius,this.maxTargetRadius),this.target.add(this.cursor);let r=!1;if(this.zoomToCursor&&this._performCursorZoom||this.object.isOrthographicCamera)this._spherical.radius=this._clampDistance(this._spherical.radius);else{let o=this._spherical.radius;this._spherical.radius=this._clampDistance(this._spherical.radius*this._scale),r=o!=this._spherical.radius}if(rn.setFromSpherical(this._spherical),rn.applyQuaternion(this._quatInverse),e.copy(this.target).add(rn),this.object.lookAt(this.target),this.enableDamping===!0?(this._sphericalDelta.theta*=1-this.dampingFactor,this._sphericalDelta.phi*=1-this.dampingFactor,this._panOffset.multiplyScalar(1-this.dampingFactor)):(this._sphericalDelta.set(0,0,0),this._panOffset.set(0,0,0)),this.zoomToCursor&&this._performCursorZoom){let o=null;if(this.object.isPerspectiveCamera){let a=rn.length();o=this._clampDistance(a*this._scale);let l=a-o;this.object.position.addScaledVector(this._dollyDirection,l),this.object.updateMatrixWorld(),r=!!l}else if(this.object.isOrthographicCamera){let a=new w(this._mouse.x,this._mouse.y,0);a.unproject(this.object);let l=this.object.zoom;this.object.zoom=Math.max(this.minZoom,Math.min(this.maxZoom,this.object.zoom/this._scale)),this.object.updateProjectionMatrix(),r=l!==this.object.zoom;let c=new w(this._mouse.x,this._mouse.y,0);c.unproject(this.object),this.object.position.sub(c).add(a),this.object.updateMatrixWorld(),o=rn.length()}else console.warn("WARNING: OrbitControls.js encountered an unknown camera type - zoom to cursor disabled."),this.zoomToCursor=!1;o!==null&&(this.screenSpacePanning?this.target.set(0,0,-1).transformDirection(this.object.matrix).multiplyScalar(o).add(this.object.position):(Uh.origin.copy(this.object.position),Uh.direction.set(0,0,-1).transformDirection(this.object.matrix),Math.abs(this.object.up.dot(Uh.direction))<Gb?this.object.lookAt(this.target):(Lm.setFromNormalAndCoplanarPoint(this.object.up,this.target),Uh.intersectPlane(Lm,this.target))))}else if(this.object.isOrthographicCamera){let o=this.object.zoom;this.object.zoom=Math.max(this.minZoom,Math.min(this.maxZoom,this.object.zoom/this._scale)),o!==this.object.zoom&&(this.object.updateProjectionMatrix(),r=!0)}return this._scale=1,this._performCursorZoom=!1,r||this._lastPosition.distanceToSquared(this.object.position)>Pf||8*(1-this._lastQuaternion.dot(this.object.quaternion))>Pf||this._lastTargetPosition.distanceToSquared(this.target)>Pf?(this.dispatchEvent(Dm),this._lastPosition.copy(this.object.position),this._lastQuaternion.copy(this.object.quaternion),this._lastTargetPosition.copy(this.target),!0):!1}_getAutoRotationAngle(t){return t!==null?Un/60*this.autoRotateSpeed*t:Un/60/60*this.autoRotateSpeed}_getZoomScale(t){let e=Math.abs(t*.01);return Math.pow(.95,this.zoomSpeed*e)}_rotateLeft(t){this._sphericalDelta.theta-=t}_rotateUp(t){this._sphericalDelta.phi-=t}_panLeft(t,e){rn.setFromMatrixColumn(e,0),rn.multiplyScalar(-t),this._panOffset.add(rn)}_panUp(t,e){this.screenSpacePanning===!0?rn.setFromMatrixColumn(e,1):(rn.setFromMatrixColumn(e,0),rn.crossVectors(this.object.up,rn)),rn.multiplyScalar(t),this._panOffset.add(rn)}_pan(t,e){let n=this.domElement;if(this.object.isPerspectiveCamera){let i=this.object.position;rn.copy(i).sub(this.target);let r=rn.length();r*=Math.tan(this.object.fov/2*Math.PI/180),this._panLeft(2*t*r/n.clientHeight,this.object.matrix),this._panUp(2*e*r/n.clientHeight,this.object.matrix)}else this.object.isOrthographicCamera?(this._panLeft(t*(this.object.right-this.object.left)/this.object.zoom/n.clientWidth,this.object.matrix),this._panUp(e*(this.object.top-this.object.bottom)/this.object.zoom/n.clientHeight,this.object.matrix)):(console.warn("WARNING: OrbitControls.js encountered an unknown camera type - pan disabled."),this.enablePan=!1)}_dollyOut(t){this.object.isPerspectiveCamera||this.object.isOrthographicCamera?this._scale/=t:(console.warn("WARNING: OrbitControls.js encountered an unknown camera type - dolly/zoom disabled."),this.enableZoom=!1)}_dollyIn(t){this.object.isPerspectiveCamera||this.object.isOrthographicCamera?this._scale*=t:(console.warn("WARNING: OrbitControls.js encountered an unknown camera type - dolly/zoom disabled."),this.enableZoom=!1)}_updateZoomParameters(t,e){if(!this.zoomToCursor)return;this._performCursorZoom=!0;let n=this.domElement.getBoundingClientRect(),i=t-n.left,r=e-n.top,o=n.width,a=n.height;this._mouse.x=i/o*2-1,this._mouse.y=-(r/a)*2+1,this._dollyDirection.set(this._mouse.x,this._mouse.y,1).unproject(this.object).sub(this.object.position).normalize()}_clampDistance(t){return Math.max(this.minDistance,Math.min(this.maxDistance,t))}_handleMouseDownRotate(t){this._rotateStart.set(t.clientX,t.clientY)}_handleMouseDownDolly(t){this._updateZoomParameters(t.clientX,t.clientX),this._dollyStart.set(t.clientX,t.clientY)}_handleMouseDownPan(t){this._panStart.set(t.clientX,t.clientY)}_handleMouseMoveRotate(t){this._rotateEnd.set(t.clientX,t.clientY),this._rotateDelta.subVectors(this._rotateEnd,this._rotateStart).multiplyScalar(this.rotateSpeed);let e=this.domElement;this._rotateLeft(Un*this._rotateDelta.x/e.clientHeight),this._rotateUp(Un*this._rotateDelta.y/e.clientHeight),this._rotateStart.copy(this._rotateEnd),this.update()}_handleMouseMoveDolly(t){this._dollyEnd.set(t.clientX,t.clientY),this._dollyDelta.subVectors(this._dollyEnd,this._dollyStart),this._dollyDelta.y>0?this._dollyOut(this._getZoomScale(this._dollyDelta.y)):this._dollyDelta.y<0&&this._dollyIn(this._getZoomScale(this._dollyDelta.y)),this._dollyStart.copy(this._dollyEnd),this.update()}_handleMouseMovePan(t){this._panEnd.set(t.clientX,t.clientY),this._panDelta.subVectors(this._panEnd,this._panStart).multiplyScalar(this.panSpeed),this._pan(this._panDelta.x,this._panDelta.y),this._panStart.copy(this._panEnd),this.update()}_handleMouseWheel(t){this._updateZoomParameters(t.clientX,t.clientY),t.deltaY<0?this._dollyIn(this._getZoomScale(t.deltaY)):t.deltaY>0&&this._dollyOut(this._getZoomScale(t.deltaY)),this.update()}_handleKeyDown(t){let e=!1;switch(t.code){case this.keys.UP:t.ctrlKey||t.metaKey||t.shiftKey?this._rotateUp(Un*this.rotateSpeed/this.domElement.clientHeight):this._pan(0,this.keyPanSpeed),e=!0;break;case this.keys.BOTTOM:t.ctrlKey||t.metaKey||t.shiftKey?this._rotateUp(-Un*this.rotateSpeed/this.domElement.clientHeight):this._pan(0,-this.keyPanSpeed),e=!0;break;case this.keys.LEFT:t.ctrlKey||t.metaKey||t.shiftKey?this._rotateLeft(Un*this.rotateSpeed/this.domElement.clientHeight):this._pan(this.keyPanSpeed,0),e=!0;break;case this.keys.RIGHT:t.ctrlKey||t.metaKey||t.shiftKey?this._rotateLeft(-Un*this.rotateSpeed/this.domElement.clientHeight):this._pan(-this.keyPanSpeed,0),e=!0;break}e&&(t.preventDefault(),this.update())}_handleTouchStartRotate(t){if(this._pointers.length===1)this._rotateStart.set(t.pageX,t.pageY);else{let e=this._getSecondPointerPosition(t),n=.5*(t.pageX+e.x),i=.5*(t.pageY+e.y);this._rotateStart.set(n,i)}}_handleTouchStartPan(t){if(this._pointers.length===1)this._panStart.set(t.pageX,t.pageY);else{let e=this._getSecondPointerPosition(t),n=.5*(t.pageX+e.x),i=.5*(t.pageY+e.y);this._panStart.set(n,i)}}_handleTouchStartDolly(t){let e=this._getSecondPointerPosition(t),n=t.pageX-e.x,i=t.pageY-e.y,r=Math.sqrt(n*n+i*i);this._dollyStart.set(0,r)}_handleTouchStartDollyPan(t){this.enableZoom&&this._handleTouchStartDolly(t),this.enablePan&&this._handleTouchStartPan(t)}_handleTouchStartDollyRotate(t){this.enableZoom&&this._handleTouchStartDolly(t),this.enableRotate&&this._handleTouchStartRotate(t)}_handleTouchMoveRotate(t){if(this._pointers.length==1)this._rotateEnd.set(t.pageX,t.pageY);else{let n=this._getSecondPointerPosition(t),i=.5*(t.pageX+n.x),r=.5*(t.pageY+n.y);this._rotateEnd.set(i,r)}this._rotateDelta.subVectors(this._rotateEnd,this._rotateStart).multiplyScalar(this.rotateSpeed);let e=this.domElement;this._rotateLeft(Un*this._rotateDelta.x/e.clientHeight),this._rotateUp(Un*this._rotateDelta.y/e.clientHeight),this._rotateStart.copy(this._rotateEnd)}_handleTouchMovePan(t){if(this._pointers.length===1)this._panEnd.set(t.pageX,t.pageY);else{let e=this._getSecondPointerPosition(t),n=.5*(t.pageX+e.x),i=.5*(t.pageY+e.y);this._panEnd.set(n,i)}this._panDelta.subVectors(this._panEnd,this._panStart).multiplyScalar(this.panSpeed),this._pan(this._panDelta.x,this._panDelta.y),this._panStart.copy(this._panEnd)}_handleTouchMoveDolly(t){let e=this._getSecondPointerPosition(t),n=t.pageX-e.x,i=t.pageY-e.y,r=Math.sqrt(n*n+i*i);this._dollyEnd.set(0,r),this._dollyDelta.set(0,Math.pow(this._dollyEnd.y/this._dollyStart.y,this.zoomSpeed)),this._dollyOut(this._dollyDelta.y),this._dollyStart.copy(this._dollyEnd);let o=(t.pageX+e.x)*.5,a=(t.pageY+e.y)*.5;this._updateZoomParameters(o,a)}_handleTouchMoveDollyPan(t){this.enableZoom&&this._handleTouchMoveDolly(t),this.enablePan&&this._handleTouchMovePan(t)}_handleTouchMoveDollyRotate(t){this.enableZoom&&this._handleTouchMoveDolly(t),this.enableRotate&&this._handleTouchMoveRotate(t)}_addPointer(t){this._pointers.push(t.pointerId)}_removePointer(t){delete this._pointerPositions[t.pointerId];for(let e=0;e<this._pointers.length;e++)if(this._pointers[e]==t.pointerId){this._pointers.splice(e,1);return}}_isTrackingPointer(t){for(let e=0;e<this._pointers.length;e++)if(this._pointers[e]==t.pointerId)return!0;return!1}_trackPointer(t){let e=this._pointerPositions[t.pointerId];e===void 0&&(e=new nt,this._pointerPositions[t.pointerId]=e),e.set(t.pageX,t.pageY)}_getSecondPointerPosition(t){let e=t.pointerId===this._pointers[0]?this._pointers[1]:this._pointers[0];return this._pointerPositions[e]}_customWheelEvent(t){let e=t.deltaMode,n={clientX:t.clientX,clientY:t.clientY,deltaY:t.deltaY};switch(e){case 1:n.deltaY*=16;break;case 2:n.deltaY*=100;break}return t.ctrlKey&&!this._controlActive&&(n.deltaY*=10),n}};function Wb(s){this.enabled!==!1&&(this._pointers.length===0&&(this.domElement.setPointerCapture(s.pointerId),this.domElement.addEventListener("pointermove",this._onPointerMove),this.domElement.addEventListener("pointerup",this._onPointerUp)),!this._isTrackingPointer(s)&&(this._addPointer(s),s.pointerType==="touch"?this._onTouchStart(s):this._onMouseDown(s)))}function Xb(s){this.enabled!==!1&&(s.pointerType==="touch"?this._onTouchMove(s):this._onMouseMove(s))}function Yb(s){switch(this._removePointer(s),this._pointers.length){case 0:this.domElement.releasePointerCapture(s.pointerId),this.domElement.removeEventListener("pointermove",this._onPointerMove),this.domElement.removeEventListener("pointerup",this._onPointerUp),this.dispatchEvent(Um),this.state=Ee.NONE;break;case 1:let t=this._pointers[0],e=this._pointerPositions[t];this._onTouchStart({pointerId:t,pageX:e.x,pageY:e.y});break}}function qb(s){let t;switch(s.button){case 0:t=this.mouseButtons.LEFT;break;case 1:t=this.mouseButtons.MIDDLE;break;case 2:t=this.mouseButtons.RIGHT;break;default:t=-1}switch(t){case Ss.DOLLY:if(this.enableZoom===!1)return;this._handleMouseDownDolly(s),this.state=Ee.DOLLY;break;case Ss.ROTATE:if(s.ctrlKey||s.metaKey||s.shiftKey){if(this.enablePan===!1)return;this._handleMouseDownPan(s),this.state=Ee.PAN}else{if(this.enableRotate===!1)return;this._handleMouseDownRotate(s),this.state=Ee.ROTATE}break;case Ss.PAN:if(s.ctrlKey||s.metaKey||s.shiftKey){if(this.enableRotate===!1)return;this._handleMouseDownRotate(s),this.state=Ee.ROTATE}else{if(this.enablePan===!1)return;this._handleMouseDownPan(s),this.state=Ee.PAN}break;default:this.state=Ee.NONE}this.state!==Ee.NONE&&this.dispatchEvent(If)}function Zb(s){switch(this.state){case Ee.ROTATE:if(this.enableRotate===!1)return;this._handleMouseMoveRotate(s);break;case Ee.DOLLY:if(this.enableZoom===!1)return;this._handleMouseMoveDolly(s);break;case Ee.PAN:if(this.enablePan===!1)return;this._handleMouseMovePan(s);break}}function Jb(s){this.enabled===!1||this.enableZoom===!1||this.state!==Ee.NONE||(s.preventDefault(),this.dispatchEvent(If),this._handleMouseWheel(this._customWheelEvent(s)),this.dispatchEvent(Um))}function Kb(s){this.enabled===!1||this.enablePan===!1||this._handleKeyDown(s)}function jb(s){switch(this._trackPointer(s),this._pointers.length){case 1:switch(this.touches.ONE){case Es.ROTATE:if(this.enableRotate===!1)return;this._handleTouchStartRotate(s),this.state=Ee.TOUCH_ROTATE;break;case Es.PAN:if(this.enablePan===!1)return;this._handleTouchStartPan(s),this.state=Ee.TOUCH_PAN;break;default:this.state=Ee.NONE}break;case 2:switch(this.touches.TWO){case Es.DOLLY_PAN:if(this.enableZoom===!1&&this.enablePan===!1)return;this._handleTouchStartDollyPan(s),this.state=Ee.TOUCH_DOLLY_PAN;break;case Es.DOLLY_ROTATE:if(this.enableZoom===!1&&this.enableRotate===!1)return;this._handleTouchStartDollyRotate(s),this.state=Ee.TOUCH_DOLLY_ROTATE;break;default:this.state=Ee.NONE}break;default:this.state=Ee.NONE}this.state!==Ee.NONE&&this.dispatchEvent(If)}function Qb(s){switch(this._trackPointer(s),this.state){case Ee.TOUCH_ROTATE:if(this.enableRotate===!1)return;this._handleTouchMoveRotate(s),this.update();break;case Ee.TOUCH_PAN:if(this.enablePan===!1)return;this._handleTouchMovePan(s),this.update();break;case Ee.TOUCH_DOLLY_PAN:if(this.enableZoom===!1&&this.enablePan===!1)return;this._handleTouchMoveDollyPan(s),this.update();break;case Ee.TOUCH_DOLLY_ROTATE:if(this.enableZoom===!1&&this.enableRotate===!1)return;this._handleTouchMoveDollyRotate(s),this.update();break;default:this.state=Ee.NONE}}function $b(s){this.enabled!==!1&&s.preventDefault()}function tS(s){s.key==="Control"&&(this._controlActive=!0,this.domElement.getRootNode().addEventListener("keyup",this._interceptControlUp,{passive:!0,capture:!0}))}function eS(s){s.key==="Control"&&(this._controlActive=!1,this.domElement.getRootNode().removeEventListener("keyup",this._interceptControlUp,{passive:!0,capture:!0}))}var Oh=class extends vi{constructor(){super();let t=new Pe;t.deleteAttribute("uv");let e=new we({side:hn}),n=new we,i=new ro(16777215,900,28,2);i.position.set(.418,16.199,.3),this.add(i);let r=new zt(t,e);r.position.set(-.757,13.219,.717),r.scale.set(31.713,28.305,28.591),this.add(r);let o=new zt(t,n);o.position.set(-10.906,2.009,1.846),o.rotation.set(0,-.195,0),o.scale.set(2.328,7.905,4.651),this.add(o);let a=new zt(t,n);a.position.set(-5.607,-.754,-.758),a.rotation.set(0,.994,0),a.scale.set(1.97,1.534,3.955),this.add(a);let l=new zt(t,n);l.position.set(6.167,.857,7.803),l.rotation.set(0,.561,0),l.scale.set(3.927,6.285,3.687),this.add(l);let c=new zt(t,n);c.position.set(-2.017,.018,6.124),c.rotation.set(0,.333,0),c.scale.set(2.002,4.566,2.064),this.add(c);let h=new zt(t,n);h.position.set(2.291,-.756,-2.621),h.rotation.set(0,-.286,0),h.scale.set(1.546,1.552,1.496),this.add(h);let u=new zt(t,n);u.position.set(-2.193,-.369,-5.547),u.rotation.set(0,.516,0),u.scale.set(3.875,3.487,2.986),this.add(u);let d=new zt(t,uo(50));d.position.set(-16.116,14.37,8.208),d.scale.set(.1,2.428,2.739),this.add(d);let f=new zt(t,uo(50));f.position.set(-16.109,18.021,-8.207),f.scale.set(.1,2.425,2.751),this.add(f);let m=new zt(t,uo(17));m.position.set(14.904,12.198,-1.832),m.scale.set(.15,4.265,6.331),this.add(m);let x=new zt(t,uo(43));x.position.set(-.462,8.89,14.52),x.scale.set(4.38,5.441,.088),this.add(x);let g=new zt(t,uo(20));g.position.set(3.235,11.486,-12.541),g.scale.set(2.5,2,.1),this.add(g);let p=new zt(t,uo(100));p.position.set(0,20,0),p.scale.set(1,.1,1),this.add(p)}dispose(){let t=new Set;this.traverse(e=>{e.isMesh&&(t.add(e.geometry),t.add(e.material))});for(let e of t)e.dispose()}};function uo(s){let t=new de;return t.color.setScalar(s),t}var mr=1337;function fo(s){mr=s>>>0}function Tn(){mr|=0,mr=mr+1831565813|0;let s=Math.imul(mr^mr>>>15,1|mr);return s=s+Math.imul(s^s>>>7,61|s)^s,((s^s>>>14)>>>0)/4294967296}var wn=(s,t)=>s+(t-s)*Tn();var Df=new Map;function ot(s,t={}){let e=JSON.stringify([s,t]);if(Df.has(e))return Df.get(e);let n=new we({color:new Mt(s),roughness:t.roughness??.62,metalness:t.metalness??0,flatShading:t.flat??!1,emissive:t.emissive?new Mt(t.emissive):new Mt(0),emissiveIntensity:t.emissiveIntensity??1,transparent:t.opacity!==void 0&&t.opacity<1,opacity:t.opacity??1,side:t.side??si,vertexColors:t.vertexColors??!1});return Df.set(e,n),n}function O(s,t,{cast:e=!0,receive:n=!0}={}){let i=new zt(s,t);return i.castShadow=e,i.receiveShadow=n,i}function z(s,t=0,e=0,n=0){return s.position.set(t,e,n),s}function le(s,t=0,e=0,n=0){return s.rotation.set(t,e,n),s}function te(s,t=1,e=t,n=t){return s.scale.set(t,e,n),s}var ge=(s,t=20,e=14)=>new Be(s,t,e),li=(s,t,e=6,n=14)=>new eo(s,t,e,n),ee=(s,t,e,n=16)=>new Ne(s,t,e,n);function Gt(s,t,e,n=.05,i=3){let r=new Qe,o=-s/2,a=-t/2;n=Math.min(n,s/2-.001,t/2-.001),r.moveTo(o+n,a),r.lineTo(o+s-n,a),r.quadraticCurveTo(o+s,a,o+s,a+n),r.lineTo(o+s,a+t-n),r.quadraticCurveTo(o+s,a+t,o+s-n,a+t),r.lineTo(o+n,a+t),r.quadraticCurveTo(o,a+t,o,a+t-n),r.lineTo(o,a+n),r.quadraticCurveTo(o,a,o+n,a);let l=Math.min(n,e/2-.001),c=new yi(r,{depth:Math.max(e-2*l,.001),bevelEnabled:!0,bevelThickness:l,bevelSize:l*.999,bevelSegments:i,curveSegments:i});return c.translate(0,0,-(e-2*l)/2),c.scale(s/(s+2*l*.999),t/(t+2*l*.999),1),c.computeVertexNormals(),c}function ka(s,t,e,n=24,i=10,r=!1){let o=new ri(s,r),a=new Ln(o,n,1,i,r),l=a.attributes.position,c=o.computeFrenetFrames(n,r),h=new w,u=new w;for(let d=0;d<=n;d++){let f=d/n,m=t+(e-t)*f;o.getPointAt(f,u);for(let x=0;x<=i;x++){let g=d*(i+1)+x;h.fromBufferAttribute(l,g).sub(u).multiplyScalar(m).add(u),l.setXYZ(g,h.x,h.y,h.z)}}return l.needsUpdate=!0,a.computeVertexNormals(),a}function Uf(s,t=1){s.computeVertexNormals();let e=s.attributes.position,n=s.attributes.normal,i=new Float32Array(e.count*2);for(let r=0;r<e.count;r++){let o=e.getX(r),a=e.getY(r),l=e.getZ(r),c=Math.abs(n.getX(r)),h=Math.abs(n.getY(r)),u=Math.abs(n.getZ(r)),d,f;h>=c&&h>=u?(d=o,f=l):c>=u?(d=l,f=a):(d=o,f=a),i[r*2]=d/t,i[r*2+1]=f/t}return s.setAttribute("uv",new pe(i,2)),s}var Lf=new Map;function Nn(s,t,e,n=.42,i=1,r=1,o=28){let a=[s,t,e,n,i,r,o].join(",");if(Lf.has(a))return Lf.get(a);let l=new Be(1,o,Math.round(o*.75));l.rotateY(Math.PI);let c=l.attributes.position,h=u=>Math.sign(u)*Math.pow(Math.abs(u),n);for(let u=0;u<c.count;u++){let d=c.getX(u),f=c.getY(u),m=c.getZ(u),x=(f+1)/2,g=r+(i-r)*x;c.setXYZ(u,h(d)*s/2*g,h(f)*t/2,h(m)*e/2*(.5+.5*g))}return l.computeVertexNormals(),Lf.set(a,l),l}function Fm(s={}){let t=ot(s.skin??"#e0ac85",{roughness:.55}),e=ot(s.shirt??"#5b7fa6"),n=ot(s.pants??"#3d4f6e",{roughness:.75}),i=ot(s.boots??"#2a211b",{roughness:.45}),r=ot(s.hair??"#4a3426",{roughness:.8}),o=ot("#1b1512",{roughness:.4}),a=s.build??1,l=new At;l.rotation.order="YXZ",l.name="person";let c={},h=z(new At,0,.95,0);l.add(h),c.hips=h,h.add(te(O(ge(.17,18,12),n),1.12*a,.85,.82));for(let p of[1,-1]){let y=p===1?"L":"R",_=z(new At,.095*p*a,-.02,0);h.add(_),c["hip"+y]=_,_.add(z(O(li(.088,.3),n),0,-.2,0));let v=z(new At,0,-.44,0);_.add(v),c["knee"+y]=v,v.add(z(O(li(.072,.3),n),0,-.2,0));let R=s.tallBoots;v.add(z(O(li(R?.078:.076,R?.26:.1),i),0,R?-.27:-.37,0));let E=z(new At,0,-.45,0);v.add(E),c["ankle"+y]=E,E.add(z(O(Nn(.12,.09,.27,.35),i),0,-.005,.05))}let u=z(new At,0,.04,0);if(h.add(u),c.spine=u,u.add(z(O(Nn(.4*a,.62,.25,.42,1,.8),e),0,.28,0)),s.vest){let p=ot(s.vest,{roughness:.5});if(u.add(z(O(Nn(.415*a,.56,.265,.42,1,.82),p),0,.26,0)),s.vestStripe!==!1){let y=ot(s.vestStripe??"#e9eef0",{roughness:.3,emissive:"#3a3a3a"});u.add(z(O(Nn(.42*a,.045,.272,.3,1,1),y),0,.36,0)),u.add(z(O(Nn(.4*a,.045,.26,.3,1,1),y),0,.17,0))}}if(s.apron){let p=ot(s.apron,{roughness:.7});u.add(z(O(Nn(.37*a,.42,.255,.42,1,.95),p),0,.14,0));for(let y of["L","R"])c["hip"+y].add(z(O(li(.088,.28),p),0,-.24,.005))}if(s.jacket){let p=ot(s.jacket,{roughness:.7});u.add(z(O(Nn(.42*a,.62,.27,.42,1,.85),p),0,.27,0))}let d=z(new At,0,.52,0);u.add(d),c.neck=d,d.add(z(O(ee(.05,.06,.1,12),t),0,.03,0));let f=z(new At,0,.155,.01);d.add(f),c.head=f,f.add(te(O(ge(.122,24,18),t),.94,1.08,1));for(let p of[1,-1])f.add(z(O(ge(.016,10,8),o),.042*p,.018,.104)),f.add(z(le(O(Gt(.045,.012,.012,.005,1),r),0,0,(s.brows??.12)*p),.044*p,.056,.106)),f.add(z(te(O(ge(.026,10,8),t),.6,1,.8),.116*p,0,0));f.add(z(te(O(ge(.022,10,8),t),1,1,1.2),0,-.012,.118));for(let p of[1,-1])f.add(z(te(O(ge(.022,10,8),ot("#e7907a",{roughness:.7})),1,.7,.4),.068*p,-.025,.094));s.mouth==="open"?f.add(z(te(O(ge(.03,12,10),ot("#5a1f1f")),1,.8,.45),0,-.058,.103)):s.mouth==="smile"?f.add(z(le(O(new Dn(.026,.0065,6,12,Math.PI),ot("#6b2b25")),0,0,Math.PI),0,-.042,.108)):f.add(z(O(Gt(.045,.01,.01,.004,1),ot("#6b2b25")),0,-.056,.109)),s.beard&&f.add(z(te(O(ge(.1,16,12),r),1,.7,.8),0,-.07,.03));let m=s.hairStyle??"short";if(m!=="bald"){let p=O(new Be(.13,24,16,0,Math.PI*2,0,Math.PI*.52),r);f.add(le(z(te(p,.96,1.08,1.03),0,.012,-.012),-.32,0,0)),(m==="pony"||m==="bun")&&(f.add(z(O(ge(.055,12,10),r),0,m==="bun"?.07:.02,-.13)),m==="pony"&&f.add(z(le(O(li(.035,.12),r),.4,0,0),0,-.06,-.16))),m==="long"&&f.add(z(te(O(ge(.13,16,12),r),1,1.2,.7),0,-.07,-.06))}let x=s.hat;if(x==="helmet"){let p=ot(s.hatColor??"#1f2733",{roughness:.35});f.add(z(O(new Be(.142,24,14,0,Math.PI*2,0,Math.PI*.5),p),0,.03,-.005)),f.add(z(le(te(O(ee(.08,.08,.012,20,1),p),1,1,.8),.25,0,0),0,.03,.13))}else if(x==="cowboy"){let p=ot(s.hatColor??"#8a6a45",{roughness:.8});f.add(z(te(O(ee(.25,.25,.018,28),p),1,1,.9),0,.075,0)),f.add(z(te(O(ee(.1,.12,.13,20),p),1,1,1.15),0,.14,0)),f.add(z(te(O(ee(.122,.122,.025,20),ot("#3a2a1c")),1,1,1.15),0,.095,0))}else if(x==="cap"){let p=ot(s.hatColor??"#c23b32");f.add(z(O(new Be(.135,22,12,0,Math.PI*2,0,Math.PI*.5),p),0,.03,-.004)),f.add(z(le(te(O(ee(.09,.09,.012,20,1),p),1,1,1.2),.12,0,0),0,.035,.14))}else if(x==="beanie"){let p=ot(s.hatColor??"#3e6b4f",{roughness:.9});f.add(z(O(new Be(.137,22,12,0,Math.PI*2,0,Math.PI*.55),p),0,.025,-.006))}let g=s.jacket?ot(s.jacket,{roughness:.7}):e;for(let p of[1,-1]){let y=p===1?"L":"R",_=z(new At,.2*p*a,.47,0);u.add(_),c["sh"+y]=_,_.add(z(O(ge(.078,14,10),g),0,-.01,0)),_.add(z(O(li(.062,.2),g),0,-.14,0));let v=z(new At,0,-.28,0);_.add(v),c["el"+y]=v;let R=(s.sleeves??"long")==="long";v.add(z(O(li(.054,.18),R?g:t),0,-.11,0)),s.gloves&&v.add(z(O(ge(.058,12,10),ot(s.gloves)),0,-.25,.005));let E=z(new At,0,-.26,0);v.add(E),c["hand"+y]=E,E.add(te(O(ge(.052,12,10),s.gloves?ot(s.gloves):t),.85,1.1,1))}return s.scale&&l.scale.setScalar(s.scale),l.userData.J=c,l.traverse(p=>{p.isMesh&&(p.castShadow=!0,p.receiveShadow=!0)}),l}function gr(s,t){let e=s.userData.J;for(let[n,i]of Object.entries(t)){if(n==="lean"){s.rotation.set(i[0]??0,s.rotation.y,i[2]??0);continue}if(n==="drop"){e.hips.position.y=.95-i;continue}let r=e[n];r&&r.rotation.set(i[0]??0,i[1]??0,i[2]??0)}return s}var Nm=new w,Om=new Xt;function po(s,t){t===void 0&&(t=s.userData.baseY??s.position.y),s.userData.baseY=t,s.position.y=t,s.parent&&s.parent.updateWorldMatrix(!0,!1),s.updateMatrixWorld(!0),Om.copy(s.parent?s.parent.matrixWorld:new Xt).invert();let e=s.userData.J,n=1/0;for(let i of["ankleL","ankleR"])e[i].getWorldPosition(Nm).applyMatrix4(Om),n=Math.min(n,Nm.y);return s.position.y=t+(.05*s.scale.y-(n-t)),s}var bi={stand:{shL:[0,0,.08],shR:[0,0,-.08],elL:[-.15],elR:[-.15]},haul:{lean:[.32],spine:[-.1],neck:[-.15],head:[-.05],shL:[-1.15,0,-.08],shR:[-1.2,0,.08],elL:[-.35,0,0],elR:[-.3,0,0],hipL:[-.88],kneeL:[.3],ankleL:[.35],hipR:[-.32],kneeR:[.75],ankleR:[-.3]},push:{lean:[-.42],spine:[.08],neck:[-.35],shL:[-1.25,0,-.12],shR:[-1.25,0,.12],elL:[-.55],elR:[-.55],hipL:[.12],kneeL:[.65],ankleL:[-.2],hipR:[.85],kneeR:[.05],ankleR:[-.4]},shrug:{shL:[-.25,0,2.3],shR:[-.25,0,-2.3],elL:[-.25,0,.6],elR:[-.25,0,-.6],neck:[-.15],head:[-.15,0,.12],hipL:[0,0,.06],hipR:[0,0,-.06]},groom:{spine:[.05],neck:[-.1],shR:[-1.7,.2,.15],elR:[-.5],shL:[-.5,0,.25],elL:[-.9],hipL:[-.15],kneeL:[.15],hipR:[.1]},ride:{hipL:[-1.25,0,.42],kneeL:[1.15],ankleL:[-.2],hipR:[-1.25,0,-.42],kneeR:[1.15],ankleR:[-.2],spine:[.05],shL:[-.55,0,.15],shR:[-.55,0,-.15],elL:[-.9],elR:[-.9]},farrier:{drop:.3,lean:[0],spine:[.85],neck:[-.55],hipL:[-1.25,0,.2],kneeL:[1.6],ankleL:[-.3],hipR:[-.55,0,-.25],kneeR:[1.65],ankleR:[.6],shL:[-.9,0,-.1],shR:[-.9,0,.1],elL:[-.6],elR:[-.6]},barrow:{lean:[-.08],spine:[.15],shL:[-.35,0,.12],shR:[-.35,0,-.12],elL:[-.25],elR:[-.25],hipL:[-.45],kneeL:[.3],hipR:[.35],kneeR:[.35],ankleR:[.2]},carry:{lean:[.06],spine:[-.08],shL:[-.75,0,-.35],shR:[-.75,0,.35],elL:[-.95,.4],elR:[-.95,-.4],hipL:[-.35],kneeL:[.25],hipR:[.3],kneeR:[.3]},lead:{shR:[-.55,0,-.18],elR:[-.6],shL:[.25,0,.1],elL:[-.2],hipL:[-.35],kneeL:[.2],hipR:[.3],kneeR:[.35]},offer:{shR:[-1.45,0,-.1],elR:[-.15],shL:[0,0,.1],elL:[-.2],spine:[.08],neck:[-.15]},hose:{shR:[-.95,.1,-.1],elR:[-.4],shL:[-.7,-.1,.25],elL:[-1.1],spine:[.05],hipL:[-.2],kneeL:[.15],hipR:[.15]},lunge:{shL:[-.25,0,1.25],elL:[-.2],shR:[-.5,0,-.9],elR:[-.4],neck:[0,.6,0],spine:[0,.2,0]},sit:{drop:.45,hipL:[-1.5,0,.1],kneeL:[1.5],hipR:[-1.5,0,-.1],kneeR:[1.5],shL:[-.4,0,.1],shR:[-.4,0,-.1],elL:[-1.1],elR:[-1.1],spine:[.1]},jockey:{spine:[1.2],neck:[-.85],head:[-.25],hipL:[-.95,0,.5],kneeL:[1.45],ankleL:[-.25],hipR:[-.95,0,-.5],kneeR:[1.45],ankleR:[-.25],shL:[-1.95,0,-.05],elL:[-.5],shR:[-1.95,0,.05],elR:[-.5]},jockeyWalk:{spine:[.3],neck:[-.2],head:[0],hipL:[-1.15,0,.5],kneeL:[1.55],ankleL:[-.25],hipR:[-1.15,0,-.5],kneeR:[1.55],ankleR:[-.25],shL:[-.75,0,.1],elL:[-.95],shR:[-.75,0,-.1],elR:[-.95]},binoculars:{shL:[-1.2,0,-.54],elL:[-1.6],shR:[-1.2,0,.54],elR:[-1.6],neck:[-.05]},type:{drop:.45,hipL:[-1.5,0,.12],kneeL:[1.5],hipR:[-1.5,0,-.12],kneeR:[1.5],ankleL:[0],ankleR:[0],spine:[.14],neck:[.05],head:[.22],shL:[-.62,0,-.14],elL:[-1.02],shR:[-.62,0,.14],elR:[-1.02]},phone:{shR:[-.55,0,.32],elR:[-1.55],shL:[.05,0,.1],elL:[-.25],neck:[.25],head:[.25]},point:{shR:[-1.5,0,-.35],elR:[-.05],shL:[0,0,.1],elL:[-.3],neck:[0,-.3,0]}};function Nf(s,t={}){let e=Math.sin(s*Math.PI*2)*.42;return{shL:[e*.7,0,.08],shR:[-e*.7,0,-.08],elL:[-.25],elR:[-.25],hipL:[-e-.05],kneeL:[Math.max(0,e)*.85+.1],hipR:[e-.05],kneeR:[Math.max(0,-e)*.85+.1],ankleL:[0],ankleR:[0],spine:[.03],neck:[0],head:[0],...t}}var nS={bay:{body:"#7b3f22",points:"#211813",mane:"#1d1511",muzzle:"#3a2a22"},chestnut:{body:"#a35226",points:"#a35226",mane:"#7c3b1a",muzzle:"#6a3a26"},flaxen:{body:"#9e5a2c",points:"#9e5a2c",mane:"#e7cf9e",muzzle:"#6a3a26"},grey:{body:"#d3d0ca",points:"#a9a49c",mane:"#8d8780",muzzle:"#6f6862"},palomino:{body:"#d6a24e",points:"#d6a24e",mane:"#f3e6c6",muzzle:"#8a6a4a"},black:{body:"#2b2521",points:"#1c1816",mane:"#141110",muzzle:"#2a2420"},dun:{body:"#c6a275",points:"#2d2218",mane:"#2d2218",muzzle:"#4a3a2c"}};function Fh(s={}){let t=nS[s.coat??"bay"],e=ot(t.body,{roughness:.55}),n=ot(t.points,{roughness:.55}),i=ot(t.mane,{roughness:.8}),r=ot(t.muzzle,{roughness:.6}),o=ot("#2c2622",{roughness:.45}),a=ot("#f3efe8",{roughness:.6}),l=ot("#120d0b",{roughness:.2}),c=s.socks??[],h=new At;h.name="horse",h.rotation.order="YXZ";let u={},d=z(new At,0,0,-.62);h.add(d),u.pivot=d;let f=z(new At,0,0,.62);d.add(f),u.body=f;let m=!s.headOnly,x=s.tb?.86:1;m&&f.add(z(le(te(O(li(.36,.95,10,22),e),.92*x,1,1.12),Math.PI/2,0,0),0,1.2,-.02)),m&&f.add(z(te(O(ge(.37,24,18),e),.88*x,1.08,.9),0,1.2,.5)),m&&f.add(z(te(O(ge(.4,24,18),e),.96*x,1.02,1),0,1.26,-.55)),m&&f.add(z(te(O(ge(.2,16,12),e),.72*x,1,1.5),0,1.43,.36));let g=z(new At,0,1.36,.62);f.add(g),u.neck=g,g.rotation.x=.62,g.add(z(te(O(ee(.15,.25,.85,22),e),.68,1,1.05),0,.38,0)),g.add(z(te(O(ge(.25,18,12),e),.68,.8,1.05),0,-.02,0));for(let v=0;v<9;v++){let R=.02+v*.09,E=.25+(.15-.25)*((R+.045)/.85),A=O(Nn(.08,.14,.11,.5),i);g.add(le(z(A,.03+v%2*.01,R,-E*1.05+.03),.15,0,.18+v%2*.08))}let p=z(new At,0,.8,.02);g.add(p),u.head=p,p.rotation.x=.32,p.scale.setScalar(1.08),p.add(z(te(O(ge(.15,20,16),e),.78,1,1.15),0,0,.02)),p.add(z(te(O(ge(.12,16,12),e),.72,.85,1.05),0,-.07,0)),p.add(z(le(te(O(ee(.085,.12,.42,18),e),.8,1,1),Math.PI/2,0,0),0,.005,.27)),p.add(z(te(O(ge(.1,18,14),r),.86,.86,1),0,-.015,.48));for(let v of[1,-1]){p.add(z(O(ge(.016,8,6),l),.04*v,.025,.565)),p.add(z(te(O(ge(.03,12,10),l),.6,1,1.1),.108*v,.05,.07));let R=O(new ys(.045,.17,10),e);p.add(le(z(R,.07*v,.17,-.07),-.35,0,-.25*v))}if(p.add(le(z(O(Gt(.09,.05,.14,.025,2),i),0,.13,.05),-.4,0,0)),s.blaze&&p.add(le(z(O(Gt(.065,.014,.42,.007,1),a),0,.098,.28),.085,0,0)),s.star&&p.add(z(te(O(ge(.04,10,8),a),1,.3,1.2),0,.125,.1)),s.halter){let v=ot(s.halter,{roughness:.45});p.add(z(te(O(new Dn(.105,.014,6,24),v),.82,1,1),0,0,.36)),p.add(le(z(te(O(new Dn(.155,.014,6,24),v),.82,1,1),0,-.02,-.04),.25,0,0)),p.add(le(z(O(ee(.012,.012,.36,6),v),0,-.1,.17),Math.PI/2-.2,0,0));let R=z(new At,0,-.115,.36);p.add(R),u.ring=R,p.add(z(le(O(new Dn(.022,.007,6,12),ot("#b8b8b0",{metalness:.8,roughness:.3})),0,Math.PI/2,0),0,-.115,.36))}let y=(v,R)=>{let E=z(new At,.17*v,1.08,.52);f.add(E),u[R+"Hip"]=E,E.add(z(te(O(ge(.11,14,12),e),.85,1.4,1),0,-.06,0)),E.add(z(O(ee(.105,.072,.5,14),e),0,-.25,0));let A=z(new At,0,-.5,0);E.add(A),u[R+"Knee"]=A;let C=c.includes(R)?a:n;A.add(te(O(ge(.078,12,10),n),.9,1,1.05)),A.add(z(O(ee(.056,.06,.32,12),C),0,-.17,0)),A.add(z(O(ge(.07,12,10),C),0,-.36,0)),A.add(z(O(ee(.052,.06,.1,12),C),0,-.43,.012)),A.add(z(O(ee(.066,.082,.09,14),o),0,-.515,.018))},_=(v,R)=>{let E=z(new At,.19*v,1.15,-.62);f.add(E),u[R+"Hip"]=E,E.add(z(te(O(ge(.15,16,12),e),.78,1.5,1.05),0,-.12,0)),E.add(le(z(O(ee(.115,.072,.57,14),e),0,-.275,-.07),.25,0,0));let A=z(new At,0,-.55,-.14);E.add(A),u[R+"Hock"]=A;let C=c.includes(R)?a:n;A.add(te(O(ge(.078,12,10),n),.85,1.1,1.25)),A.add(z(O(ee(.057,.06,.34,12),C),0,-.18,0)),A.add(z(O(ge(.07,12,10),C),0,-.38,0)),A.add(z(O(ee(.052,.06,.1,12),C),0,-.45,.012)),A.add(z(O(ee(.066,.082,.09,14),o),0,-.535,.018))};if(m&&(y(1,"fl"),y(-1,"fr"),_(1,"hl"),_(-1,"hr")),m){let v=z(new At,0,1.47,-.92);f.add(v),u.tail=v;let R=[new w(0,.02,.04),new w(0,-.04,-.09),new w(0,-.3,-.15),new w(0,-.62,-.13),new w(0,-.92,-.08)];v.add(O(ka(R,.075,.14,24,14),i)),v.add(z(te(O(ge(.14,14,10),i),1,.75,1),0,-.92,-.08));for(let E of[1,-1])v.add(O(ka([new w(0,-.1,-.1),new w(.04*E,-.45,-.17),new w(.07*E,-.86,-.1)],.05,.08,16,10),i))}if(s.saddle&&m){let v=ot(s.pad??"#2f5d8a",{roughness:.8,side:tn}),R=ot(s.leather??"#5a3420",{roughness:.4}),E=O(new Ne(.375,.375,.62,28,1,!0,Math.PI-1.15,2.3),v);if(f.add(z(le(te(E,.92*x,1,1.12),Math.PI/2,0,0),0,1.2,.14)),s.padTrim){let C=O(new Ne(.378,.378,.62,28,1,!0,Math.PI-1.2,.08),ot(s.padTrim,{roughness:.7,side:tn})),S=C.clone();S.geometry=new Ne(.378,.378,.62,28,1,!0,Math.PI+1.12,.08);for(let M of[C,S])f.add(z(le(te(M,.92*x,1,1.12),Math.PI/2,0,0),0,1.2,.14))}let A=O(new Ne(.385,.385,.4,28,1,!0,Math.PI-.95,1.9),ot(s.leather??"#5a3420",{roughness:.4,side:tn}));f.add(z(le(te(A,.92*x,1,1.12),Math.PI/2,0,0),0,1.2,.14)),f.add(z(O(Nn(.32,.09,.46,.4),R),0,1.63,.12)),f.add(le(z(O(Nn(.3,.13,.08,.4),R),0,1.68,-.08),-.2,0,0)),f.add(le(z(O(Nn(.2,.12,.09,.4),R),0,1.67,.32),.25,0,0));for(let C of[1,-1]){let S=s.shortIrons,M=S?1.42:1.27,D=S?.22:.5,V=S?1.28:.99;f.add(z(O(Gt(.03,D,.012,.005,1),R),.36*x*C,M,.16)),f.add(z(le(O(new Dn(.05,.01,6,14),ot("#9c9c95",{metalness:.8,roughness:.3})),0,Math.PI/2,0),.36*x*C,V,.16))}u.seat=z(new At,0,1.66,.12),f.add(u.seat)}if(s.rug&&m){let v=ot(s.rug,{roughness:.85,side:tn}),R=O(new Ne(.385,.385,1.45,30,1,!0,Math.PI-1.9,3.8),v);f.add(z(le(te(R,.95*x,1,1.15),Math.PI/2,0,0),0,1.22,-.06));let E=ot(s.rugTrim??"#e9e2d0",{roughness:.8,side:tn});for(let A of[-.78,.66]){let C=O(new Ne(.39,.39,.05,30,1,!0,Math.PI-1.9,3.8),E);f.add(z(le(te(C,.95*x,1,1.15),Math.PI/2,0,0),0,1.22,A))}}if(s.sheet&&m){let v=ot(s.sheet,{roughness:.8,side:tn}),R=O(new Be(.43,28,12,0,Math.PI*2,0,1.08),v);if(f.add(z(te(R,.98*x,1.04,1.28),0,1.23,-.5)),s.sheetTrim){let E=O(new Be(.434,28,2,0,Math.PI*2,1,.1),ot(s.sheetTrim,{roughness:.7,side:tn}));f.add(z(te(E,.98*x,1.04,1.28),0,1.23,-.5))}}return s.scale&&h.scale.setScalar(s.scale),h.userData.J=u,h.userData.opts=s,h.traverse(v=>{v.isMesh&&(v.castShadow=!0,v.receiveShadow=!0)}),h.userData.horse=!0,h}function Bh(s,t){let e=s.userData.J;t.neck!==void 0&&(e.neck.rotation.x=t.neck),t.neckY!==void 0&&(e.neck.rotation.y=t.neckY),t.head!==void 0&&(e.head.rotation.x=t.head),t.headY!==void 0&&(e.head.rotation.y=t.headY),t.headZ!==void 0&&(e.head.rotation.z=t.headZ),t.tail&&e.tail.rotation.set(...t.tail),t.pitch!==void 0&&(e.pivot.rotation.x=t.pitch),t.lift!==void 0&&(e.pivot.position.y=t.lift);for(let n of["flHip","flKnee","frHip","frKnee","hlHip","hlHock","hrHip","hrHock"])t[n]!==void 0&&(e[n].rotation.x=t[n]);return s}var Bm={stand:{neck:.62,head:.32,tail:[.12,0,0]},alert:{neck:.35,head:.55,tail:[.2,0,0]},graze:{neck:2.15,head:-.45,pitch:.04,flHip:-.1,frHip:.12,tail:[.08,0,0]},balk:{neck:.2,head:.6,pitch:.07,lift:-.04,flHip:-.42,frHip:-.35,flKnee:.05,frKnee:.05,hlHip:-.18,hrHip:-.12,hlHock:.1,hrHock:.1,tail:[.5,0,.2]},shoe:{neck:.7,head:.4,flHip:.35,flKnee:1.9,tail:[.1,0,0]},rest:{neck:.8,head:.5,hrHip:-.05,hrHock:-.25,tail:[.05,0,0]}};function zh(s,t,e="walk"){let n=s.userData.J,i=Math.PI*2,r,o,a,l,c;e==="gallop"?(r={hl:0,hr:.12,fl:.45,fr:.57},o=.78,a=1.6,l=.1,c=.05):e==="canter"?(r={hr:0,hl:.33,fr:.33,fl:.6},o=.55,a=1.3,l=.08,c=.07):e==="trot"?(r={hl:0,fr:0,hr:.5,fl:.5},o=.42,a=1.1,l=.04,c=0):(r={hl:0,fl:.25,hr:.5,fr:.75},o=.3,a=.8,l=.015,c=0);for(let h of["fl","fr","hl","hr"]){let u=(t+r[h])*i,d=Math.sin(u),f=Math.max(0,Math.cos(u)),m=h[0]==="f";n[h+"Hip"].rotation.x=-d*o*(m?1:.8),m?n[h+"Knee"].rotation.x=f*a:n[h+"Hock"].rotation.x=-f*a*.8}n.pivot.position.y=Math.abs(Math.sin(t*i))*l-l*.5,n.pivot.rotation.x=Math.sin(t*i)*c,e==="gallop"?(n.neck.rotation.x=.9+Math.sin(t*i)*.1,n.head.rotation.x=.45):n.neck.rotation.x=.55+Math.sin(t*i*2)*(e==="walk"?.05:.08),n.tail.rotation.x=e==="gallop"?.72:e==="canter"?.55:.2}function iS(s){let t=new Qe;if(s.type==="circle")t.absarc(0,0,s.r,0,Math.PI*2,!1);else{let e=s.w,n=s.d,i=s.r,r=-e/2,o=-n/2;t.moveTo(r+i,o),t.lineTo(r+e-i,o),t.absarc(r+e-i,o+i,i,-Math.PI/2,0,!1),t.lineTo(r+e,o+n-i),t.absarc(r+e-i,o+n-i,i,0,Math.PI/2,!1),t.lineTo(r+i,o+n),t.absarc(r+i,o+n-i,i,Math.PI/2,Math.PI,!1),t.lineTo(r,o+i),t.absarc(r+i,o+i,i,Math.PI,Math.PI*1.5,!1)}return t}function zm(s){let t=new At;t.name="island";let e=iS(s),n=s.thick??1.2,i=s.segments??160,r=s.taper??.32,a=e.getSpacedPoints(i).slice(0,i).map(_=>new w(_.x,0,-_.y)),l=a.map((_,v)=>{let R=a[(v-1+i)%i],A=a[(v+1)%i].clone().sub(R);return new w(A.z,0,-A.x).normalize()});l[0].dot(a[0])<0&&l.forEach(_=>_.negate());let c=new Zi(e,32);c.rotateX(-Math.PI/2),t.add(O(c,s.topMaterial,{cast:!1,receive:!0}));let h=[[0,0,1],[.1,0,1],[n*.55,-r*.35,.93],[n,-r,.84]],u=[],d=[],f=[];for(let[_,v,R]of h)for(let E=0;E<=i;E++){let A=E%i,C=a[A],S=l[A];u.push(C.x+S.x*v,-_,C.z+S.z*v),d.push(R,R,R)}for(let _=0;_<h.length-1;_++)for(let v=0;v<i;v++){let R=_*(i+1)+v,E=R+1,A=R+(i+1),C=A+1;f.push(R,A,E,E,A,C)}let m=new $t;m.setAttribute("position",new kt(u,3)),m.setAttribute("color",new kt(d,3)),m.setIndex(f),m.computeVertexNormals();let x=s.sideMaterial??new we({color:s.sideColor??"#f3f7f5",vertexColors:!0,roughness:.5});x.userData.side=!0,t.add(O(m,x,{cast:!0,receive:!0}));let g=new Qe(a.map((_,v)=>new nt(_.x-l[v].x*r,-(_.z-l[v].z*r)))),p=new Zi(g,1);p.rotateX(Math.PI/2),p.translate(0,-n,0);let y=s.bottomMaterial??new we({color:s.sideColor??"#f3f7f5",roughness:.6});if(y.userData.side=!0,t.add(O(p,y,{cast:!1,receive:!1})),s.rim!==!1){let _=a.map((S,M)=>S.clone().addScaledVector(l[M],.035).setY(.02)),v=new de({color:new Mt(s.rimColor??"#1fa774").multiplyScalar(s.rimGlow??1),toneMapped:!1});v.userData.rim=1;let R=new zt(new Ln(new ri(_,!0),i*2,.05,6,!0),v);R.userData.noAO=!0,t.add(R);let E=a.map((S,M)=>S.clone().addScaledVector(l[M],-r+.02).setY(-n)),A=new de({color:s.rimColor??"#1fa774",transparent:!0,opacity:.55,toneMapped:!1});A.userData.rim=2;let C=new zt(new Ln(new ri(E,!0),i*2,.03,5,!0),A);C.userData.noAO=!0,t.add(C)}return t.userData.shape=e,t.userData.size={w:s.w??s.r*2,d:s.d??s.r*2,r:s.r??0,T:n},t}function mo(s,t){let e=document.createElement("canvas");return e.width=s,e.height=t,[e,e.getContext("2d")]}function go(s,t=!0,e=!0){let n=new jn(s);return t&&(n.wrapS=n.wrapT=Sn),e&&(n.colorSpace=ke),n.anisotropy=8,n.needsUpdate=!0,t&&(n.userData.world=!0),n}function km(s,t,e){let r=128/Math.max(s,t),o=Math.round(s*r+128),a=Math.round(t*r+128),[l,c]=mo(o,a);return c.shadowColor="rgba(0,0,0,1)",c.shadowBlur=64*.55,c.shadowOffsetX=4e3,c.fillStyle="#000",c.beginPath(),c.roundRect(-3936,64,s*r,t*r,e*r),c.fill(),go(l,!1,!1)}var $i={white:{bg:["#ffffff","#fdfdfb","#f4f5f1"],dot:[30/255,74/255,76/255,.06],vig:0,rim:"#9fb5aa",rimGlow:1,ring:"#28595A",ringOpacity:.22,sky:"#eef2ef",fill:"#eae9e2",side:"#f5f3eb",flow:"#28595A",packet:"#1E4A4C",shadow:.06},teal:{bg:["#336a6b","#28595A","#1E4A4C"],dot:[169/255,188/255,178/255,.12],vig:0,rim:"#A9BCB2",rimGlow:1.2,ring:"#A9BCB2",ringOpacity:.45,sky:"#dfe7e3",fill:"#e2e6e0",side:"#f5f3eb",flow:"#A9BCB2",packet:"#D9C393",shadow:.34}};$i.light=$i.white;$i.page={...$i.white,bg:["#ffffff","#ffffff","#ffffff"],dot:[30/255,74/255,76/255,.16],edgeFade:1};function Hm(){fo(23);let[s,t]=mo(512,512);t.fillStyle="#6f8b72",t.fillRect(0,0,512,512),t.fillStyle="rgba(242,245,236,0.10)",t.fillRect(0,0,512,256);let e=["#68846b","#7a957b","#617c64","#84a084"];for(let n=0;n<9e3;n++){t.strokeStyle=e[Tn()*e.length|0],t.globalAlpha=wn(.25,.55),t.lineWidth=wn(.8,1.6);let i=Tn()*512,r=Tn()*512;t.beginPath(),t.moveTo(i,r),t.lineTo(i+wn(-2,2),r-wn(2,6)),t.stroke()}return t.globalAlpha=1,go(s)}function Vm(){fo(61);let[s,t]=mo(512,512);t.fillStyle="#e4d6bd",t.fillRect(0,0,512,512);let e=512/8;for(let n=0;n<8;n++){let i=n*e,r=n*197%512;t.fillStyle=`rgba(${150+wn(-10,10)},${120+wn(-10,10)},86,${wn(.04,.12)})`,t.fillRect(0,i,512,e);for(let o=0;o<40;o++)t.fillStyle="rgba(150,118,80,0.07)",t.fillRect(Tn()*512,i+Tn()*e,wn(20,90),1.2);t.fillStyle="rgba(120,92,62,0.28)",t.fillRect(0,i,512,1.5);for(let o of[r,(r+256)%512])t.fillRect(o,i,1.5,e)}return go(s)}function Gm(){let[s,t]=mo(256,256);t.fillStyle="#eaf4ef",t.fillRect(0,0,256,256),t.strokeStyle="rgba(20,128,90,0.16)",t.lineWidth=2,t.beginPath(),t.moveTo(0,1),t.lineTo(256,1),t.moveTo(1,0),t.lineTo(1,256),t.stroke(),t.strokeStyle="rgba(20,128,90,0.07)",t.lineWidth=1.5,t.beginPath();for(let e of[64,128,192])t.moveTo(0,e),t.lineTo(256,e),t.moveTo(e,0),t.lineTo(e,256);return t.stroke(),go(s)}function Wm(){fo(41);let[s,t]=mo(512,512);t.fillStyle="#6a4c38",t.fillRect(0,0,512,512);for(let e=0;e<6e3;e++)t.fillStyle=Tn()<.5?"rgba(70,48,34,0.55)":"rgba(150,112,84,0.45)",t.fillRect(Tn()*512,Tn()*512,wn(1,4),wn(1,2));for(let e=0;e<40;e++){let n=Tn()*512;t.fillStyle="rgba(52,36,26,0.18)",t.fillRect(0,n,512,wn(2,5))}return go(s)}function Xm(){fo(51);let[s,t]=mo(512,512);t.fillStyle="#d8d5cb",t.fillRect(0,0,512,512);for(let e=0;e<9e3;e++)t.fillStyle=Tn()<.5?"rgba(160,150,132,0.45)":"rgba(240,236,226,0.5)",t.fillRect(Tn()*512,Tn()*512,wn(1,3),wn(1,3));return go(s)}function Ym(s,t,e=.25,n=.018){let i=s.clone().lerp(t,.5);i.y-=e;let r=s.clone().lerp(i,.5);r.y-=e*.35;let o=t.clone().lerp(i,.5);return o.y-=e*.35,ka([s,r,i,o,t],n,n,24,6)}function qm(s=4.2,{bays:t=4,rail:e="#2f4446",floor:n="#3d3a36"}={}){let i=new At,r=ot(e,{roughness:.45,metalness:.3}),o=new qi(s-1.35,s+.2,72,1);o.rotateX(-Math.PI/2),i.add(z(O(o,ot(n,{roughness:.95}),{cast:!1}),0,.02,0));let a=new _s(s-1.35,48);a.rotateX(-Math.PI/2),i.add(z(O(a,ot("#c9c3b5",{roughness:.9}),{cast:!1}),0,.02,0));let l=28,c=1;for(let u=0;u<l;u++){if(u===c)continue;let d=u/l*Math.PI*2,f=(u+1)/l*Math.PI*2,m=[Math.cos(d)*(s+.25),Math.sin(d)*(s+.25)],x=[Math.cos(f)*(s+.25),Math.sin(f)*(s+.25)];u!==c+1&&i.add(z(O(ee(.045,.05,1.3,8),r),m[0],.65,m[1]));let g=Math.hypot(x[0]-m[0],x[1]-m[1]);for(let p of[.62,1.25]){let y=O(ee(.03,.03,g,6),r),_=new At;_.add(le(y,0,0,Math.PI/2)),_.position.set((m[0]+x[0])/2,p,(m[1]+x[1])/2),_.rotation.y=-Math.atan2(x[1]-m[1],x[0]-m[0]),i.add(_)}}i.add(z(O(ee(.22,.28,2.9,16),ot("#e9e6df",{roughness:.5})),0,1.45,0)),i.add(z(O(ee(.55,.55,.35,20),r),0,2.95,0)),i.add(z(O(new ys(.85,.45,20),ot("#1E4A4C",{roughness:.5})),0,3.35,0));let h=new At;i.add(h);for(let u=0;u<t;u++){let d=u/t*Math.PI*2,f=new At;f.rotation.y=-d,h.add(f),f.add(z(le(O(ee(.04,.04,s-.3,6),r),0,0,Math.PI/2),(s-.3)/2+.25,2.75,0));let m=s-1.3,x=s-.05;for(let g of[m,x])f.add(z(O(ee(.025,.025,2.1,6),r),g,1.7,0));for(let g of[.65,1.3,2])f.add(z(le(O(ee(.022,.022,x-m,6),r),0,0,Math.PI/2),(m+x)/2,g,0))}return i.userData.spin=h,i}function Of(s,{h:t=1.05,spacing:e=2.4,color:n="#f7f7f2"}={}){let i=new At,r=ot(n,{roughness:.35});for(let o=0;o<s.length-1;o++){let[a,l]=s[o],[c,h]=s[o+1],u=Math.hypot(c-a,h-l),d=Math.max(1,Math.round(u/e));for(let x=0;x<=d;x++)i.add(z(O(ee(.035,.04,t,8),r),a+(c-a)*x/d,t/2,l+(h-l)*x/d));let f=O(ee(.055,.055,u,10),r),m=new At;m.add(le(f,0,0,Math.PI/2)),m.position.set((a+c)/2,t,(l+h)/2),m.rotation.y=-Math.atan2(h-l,c-a),i.add(m)}return i}function Zm(s="#f7f7f2",t="#1E4A4C"){let e=new At;return e.add(z(O(ee(.04,.05,1.7,8),ot(s,{roughness:.4})),0,.85,0)),e.add(z(le(O(ee(.2,.2,.04,20),ot(s,{roughness:.4})),Math.PI/2,0,0),0,1.75,0)),e.add(z(le(O(new Dn(.17,.025,6,20),ot(t,{roughness:.5})),0,0,0),0,1.75,.025)),e}function Jm(s="#1E4A4C",t="#D9C393"){let e=new At,n=ot(s,{roughness:.45}),i=ot("#c9cec9",{roughness:.85}),r=ot("#1d2a30",{roughness:.15,metalness:.3}),o=ot("#1b1b1b",{roughness:.6}),a=ot("#a9aaa6",{roughness:.3,metalness:.6});e.add(z(O(Gt(2.4,2.5,5.6,.18,3),n),0,2.05,-1)),e.add(z(O(Gt(2.42,.12,5.4,.05,2),ot(t,{roughness:.4})),0,1.55,-1)),e.add(z(O(Gt(2.3,.1,5.5,.05,2),i),0,3.32,-1));for(let l of[1,-1])for(let c of[-2.6,-1.4])e.add(z(O(Gt(.04,.42,.8,.03,1),r),1.2*l,2.7,c));e.add(z(O(Gt(2.36,2.2,1.9,.22,3),n),0,1.75,2.75)),e.add(z(O(Gt(2.2,.08,1.7,.04,1),i),0,2.86,2.75)),e.add(z(O(Gt(2.2,.8,.05,.04,1),r),0,2.3,3.71));for(let l of[1,-1])e.add(z(O(Gt(.04,.7,1,.04,1),r),1.18*l,2.3,2.8));e.add(z(O(Gt(2.38,.14,1.92,.05,2),ot(t,{roughness:.4})),0,1.3,2.75)),e.add(z(O(Gt(2.3,.35,.12,.04,1),ot("#2a2a2a",{roughness:.5})),0,.75,3.7)),e.add(z(O(Gt(1.8,.3,7.6,.05,1),ot("#2a2a2a",{roughness:.6})),0,.62,-.2));for(let l of[2.6,-2,-3.1])for(let c of[1,-1])e.add(z(le(O(ee(.5,.5,.36,20),o),0,0,Math.PI/2),1*c,.5,l)),e.add(z(le(O(ee(.24,.24,.38,14),a),0,0,Math.PI/2),1*c,.5,l));return e}function Ha(s=1,t="#5c7a62"){let e=new At;e.add(z(O(ee(.1*s,.14*s,1.9*s,12),ot("#7d7266",{roughness:.9})),0,.95*s,0));let n=ot(t,{roughness:.92});return e.add(z(te(O(new Be(1.3*s,32,20),n),1,1.12,1),0,2.85*s,0)),e}function Km(s=3.2,t=4.2){let e=new At;return e.add(z(O(Gt(s,.08,t,.03,1),ot("#cfcac0",{roughness:.6}),{cast:!1}),0,.04,0)),e.add(z(O(Gt(s-.3,.012,.12,.004,1),ot("#6d6a64",{roughness:.5}),{cast:!1}),0,.085,-t/2+.3)),e.add(z(O(Gt(.16,1.1,.16,.03,1),ot("#e9e6df",{roughness:.5})),-s/2+.2,.55,-t/2+.2)),e.add(z(le(O(new Dn(.2,.035,8,20),ot("#4F7270",{roughness:.5})),0,Math.PI/2,0),-s/2+.3,.75,-t/2+.2)),e}function kh(s,{body:t="#cfd3d6",open:e=.28}={}){let n=new At,i=ot(t,{roughness:.35,metalness:.25});n.add(z(O(Gt(.34,.018,.24,.008,1),i),0,.009,0)),n.add(z(O(Gt(.3,.002,.1,.001,1),ot("#2a2f2e",{roughness:.6}),{cast:!1}),0,.0185,-.035));let r=new At;r.position.set(0,.018,-.115),r.rotation.x=-e,r.add(z(O(Gt(.34,.22,.01,.008,1),i),0,.11,-.005));let o=new zt(new Xe(.33,.21),ot("#141918",{roughness:.3}));o.position.set(0,.11,5e-4),r.add(o);let a=new zt(new Xe(.31,.19),new de({map:s,toneMapped:!1}));return a.position.set(0,.112,.001),a.userData.noAO=!0,r.add(a),n.add(r),n.userData.screen=a,n.userData.lid=r,n}function Ff(s="#28595A"){let t=new At,e=ot(s,{roughness:.65}),n=ot("#2a2f2d",{roughness:.4});t.add(z(O(Gt(.5,.08,.48,.035,2),e),0,.44,0)),t.add(z(le(O(Gt(.46,.5,.07,.035,2),e),-.12,0,0),0,.8,-.28)),t.add(z(O(ee(.03,.03,.34,8),n),0,.24,0));for(let i=0;i<5;i++){let r=i/5*Math.PI*2,o=O(Gt(.05,.035,.3,.012,1),n);o.position.set(Math.sin(r)*.15,.06,Math.cos(r)*.15),o.rotation.y=r,t.add(o),t.add(z(O(ge(.032,8,6),n),Math.sin(r)*.29,.03,Math.cos(r)*.29))}return t}function jm(s=6.2,t=1.6,{top:e="#f7f7f4",leg:n="#1E4A4C",felt:i="#4F7270"}={}){let r=new At;r.add(z(O(Gt(s,.05,t,.02,1),ot(e,{roughness:.5})),0,.725,0));let o=ot(n,{roughness:.5});for(let a of[-s/2+.15,0,s/2-.15])r.add(z(O(Gt(.06,.7,.06,.015,1),o),a,.35,t/2-.12)),r.add(z(O(Gt(.06,.7,.06,.015,1),o),a,.35,-t/2+.12)),r.add(z(O(Gt(.05,.05,t-.2,.012,1),o),a,.68,0));return r.add(z(O(Gt(s-.3,.32,.04,.015,1),ot(i,{roughness:.95})),0,.91,0)),r}function Qm(s){let t=new At,e=ot("#c9ced1",{roughness:.4,metalness:.3});t.add(z(O(Gt(2.04,1.4,.05,.02,1),e),0,1.5,0));let n=new zt(new Xe(1.95,1.3),new we({map:s,roughness:.35}));n.position.set(0,1.5,.027),n.receiveShadow=!0,t.add(n);for(let i of[-1.05,1.05])t.add(z(O(ee(.025,.025,2.25,8),e),i,1.125,0)),t.add(z(O(Gt(.05,.04,.7,.01,1),e),i,.04,0));return t.add(z(O(Gt(1.2,.03,.08,.01,1),e),0,.79,.05)),["#246A87","#A0522D","#3F7A4F"].forEach((i,r)=>t.add(z(le(O(ee(.012,.012,.12,8),ot(i)),0,0,Math.PI/2),-.3+r*.16,.815,.05))),t}function $m(s,t=3){let e=new At,n=t*9/16;e.add(O(Gt(t+.1,n+.1,.06,.02,1),ot("#151a19",{roughness:.3})));let i=new zt(new Xe(t,n),new de({map:s,toneMapped:!1}));return i.position.z=.031,i.userData.noAO=!0,e.add(i),e}function Bf(s=1,t="#55735c"){let e=new At;e.add(z(O(ee(.24*s,.18*s,.45*s,16),ot("#f2f2ee",{roughness:.5})),0,.225*s,0));let n=ot(t,{roughness:.85,flat:!0});return e.add(z(te(O(new ar(.42*s,1),n),1,1.25,1),0,.85*s,0)),e.add(z(O(new ar(.28*s,1),n),.22*s,1.15*s,.08*s)),e}function tg(s,t=1.3){let e=new At,n=t*2.05,i=t*.1;e.add(z(O(Gt(t,n,i,t*.14,3),ot("#0f1513",{roughness:.3,metalness:.2})),0,n/2,0));let r=new zt(new Xe(t*.9,n*.94),new de({map:s,toneMapped:!1}));return r.position.set(0,n/2,i/2+.002),r.userData.noAO=!0,e.add(r),e.userData.screen=r,e.userData.h=n,e}function zf(s,t,e,{depth:n=.05,radius:i=.06,color:r="#ffffff",basic:o=!0,fade:a=!1}={}){let l=new At,c=new Qe,h=Math.min(i,t/2,e/2);c.moveTo(-t/2+h,-e/2),c.lineTo(t/2-h,-e/2),c.absarc(t/2-h,-e/2+h,h,-Math.PI/2,0),c.lineTo(t/2,e/2-h),c.absarc(t/2-h,e/2-h,h,0,Math.PI/2),c.lineTo(-t/2+h,e/2),c.absarc(-t/2+h,e/2-h,h,Math.PI/2,Math.PI),c.lineTo(-t/2,-e/2+h),c.absarc(-t/2+h,-e/2+h,h,Math.PI,Math.PI*1.5);let u=new yi(c,{depth:n,bevelEnabled:!1,curveSegments:8});u.translate(0,0,-n/2);let d=new we({color:r,roughness:.5,transparent:a}),f=O(u,d);l.add(f);let m={map:s,transparent:!0,depthWrite:!a},x=o?new de({...m,toneMapped:!1}):new we({...m,roughness:.6}),g=new zt(new Xe(t,e),x);return g.position.z=n/2+.003,g.userData.noAO=!0,l.add(g),l.userData.face=g,l.userData.body=f,l.userData.setOpacity=p=>{x.opacity=p,d.opacity=p,l.visible=p>.01},l}var Pt={teal:"#1E4A4C",teal2:"#28595A",sage:"#A9BCB2",sageText:"#4F7270",sage50:"#F2F5F3",sage100:"#E5EBE8",sage200:"#D4DED8",sage300:"#BFCEC6",gold:"#D9C393",goldDeep:"#A98E57",sand:"#E8DBBE",sand50:"#F9F6EF",sand100:"#F4EDDF",ivory:"#F5F3EB",chrome:"#EEEAE0",charcoal:"#2A3435",charcoalLight:"#555D5D",meadow:"#3F7A4F",rust:"#A0522D",info:"#246A87",pillBg:"#E3F1E8",pillFg:"#2F6B4F",lawn:"#6f8b72",tree:["#4f6a56","#58735e","#617c66"],hedge:"#4c6752"},ts={horses:"#1E4A4C",locations:"#2F6B4F",health:"#6E3B2A",feed:"#5A6430",racing:"#6B4A1A",owners:"#7A4A1E",updates:"#4A3B5C",extras:"#7A3B4E",finances:"#24405A",rota:"#2E5A5E",notifications:"#3D5A63",portal:"#4A3B5C",accounts:"#2C4650"};var xo={green:"#0d3b2e",cream:"#f4f1e6",lime:"#c8f36c",markW:199,markH:116},xr=new Image,eg=new Promise(s=>{xr.onload=()=>s(!0),xr.onerror=()=>s(!1)});xr.src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAMcAAAB0CAYAAAAxWyYdAAArcklEQVR42u19e3xcZZn/93ne9yRpM5P0QgNCy02gmDZTIFJokjKIXEVWFh1v7ArCur9VWXZdXfW3/vYT6+/nb1dZF1kQ10VhFUUkrqy3WrxBaJKWQrFJ2nARwXARWy69zCRpZs77PPvHOTOZ3Cdp0k7aeT6f82kzc86Zc973/b7P/XmAEpXoYFIiYQBwaSBKVKKAKAQFlYaiRCUaDoocRc8747LomtiNIVCKGiwl9lai2QSFoqXFob5+flVT7L3RxthDxLyeWF8FoEgkuLhfokQlmsnNNpEgtLQ4AIjE64+C86+H6ofY8BvBDE1ndiS9RWegtdWF12iJc5ToSOAUgpYWV37OqhOjjas+T356Bxv+Z2J6o/qShggUuAWtrT7icVPMwChxjhLNBCg4yymq18ZOEtDHVPUaNqZKnQAiAYdgZoj80fMHTn99yzPJYucaJc5RoumDIh63WZ1iXsOZx0aaVt0kim3E/NcEVGnG96GqIDIAlAwTiO58fcsz++YC1yhxjhJNnRIJk+UUlWtiNcz6ERB9lIw5Sp0DRP0QEJTjDkRQ1T6fXe3+jTteDL+T4legSlSigkUoBMA499x50cbYJ9hgG1nbDNBRmvEdFAoiO2zTVXVkmKD4r/0bd7wQWqhkLrxwCRwlKoxbAIoWuOjaVZdH7cAWsuYmgN4wQnwaLYkQGXUihvXW4PuWObQblKhEE22ezQDWQeY1nHmsYfdFZr4aCqhz/riAyOca1rD6rj3Z0b023Ixl7rx8iUo0PrcQrINEG2PXWZatbMzV6ouoExklPo27/RIR9N8BAPH4nFpvJc4xV+X/7NwlEsG/u3YNzWVNzcSWoPxzx6KaGkVLi6torD3ekncrG/6TnFk24BaFkICJ1OlzKXl9JTa/uD+noJfAUaIZAUAChF3xYJ5qWhUtkIOxwCJNdQkC30aGazTjOxDxlNaLqk+etZpxH092dP0r4nGL1la/xDlKNL25SCQYu3ZRCAI33omLVp9SpeXl1Rn1oqr+caQ0H4yjASyAYAkpVYMBVTWg7BwrAQxSdUq0j1QHhTAIgBiUBDSjoBSpOgWvZUvXqehUuUUOGqH5djfs/uWp1qdfm2tcowSOYgFDEGc0cuGYBWvOXOrDPwGE5UR0AoCVqlhKhKOhOAqECjCBiACawakMFG6d9hoJuYbz/a/2tXd/JN83MpfIltboQTaAxOOM1lZBGIeU/WJew5nHMslppLKamN4MxQqn7mQyXEHMuUVLUKgoQBrASVRUFYDKjIE2UKTN9O9ArE7ECt0x1+XaEh0cQAzjDtGzT19MFeX1qnqBKs4D9E3EZgFxMCWhSBNAQtUNzRchFJWKMx9C1ZG1Rp3bmGzvOg/NzYx162QuTlyJc8zWphOPmxyHCP5F9LwzTlWVt0LpbVBdDdDRZBikmgWDqlMHIJSVQgAEZtO58uakqipOP4dmMB56aE75NkqcY7YoAQMkkC8uRZtipynoSlL9E4DeTJbLoYCKAKISiENEIPBhMh8CJoKTTyU7um8KQk4OjoWtBI7i5RI5M+X8eO0xnDFvJ6Z3Q+m8ABAKdYKciDRV0+i4qvOI/yt07HVI4b4+at5nYw0IWcOSkS+lOjo/EYpWipK16sgFRaShbi0xrlGlK9maxXmA8A+AO4SLXofvvgG4OLvmc2ufJr7TcOyEHygE0BELlzh83unqHj6VeVbSmTtTHd3X5+lIUgLHEQKK6qa6hQ70Xla6BkzngAnDknymziE0DwgEIgMiEA8316oo4JwPkK+Efij6QOgHNEmgfqgKaBgMIqQoU6JKAIsAtQTyQDRv5L3DxQ11IsAMAMT3v5Ma8D6IrVszmEPxVSVwTBMU88+uPcaW2Q8p0V+Q4eMhChUJFvbUADEEhgAIRMzB1YG/YRDQ1wD6rUKfh+Iphv7eEXax0vPWSL+wTe7drRl4XjpcgOO/w6WnlFUPVM6T/kHjkTcv7dGJRFgAxSJAFwE4DUpHKeEkZn6ziugBrZWsp9y5X3rp/ne+vuWZfaEe4krgOBxAkZcKOj9ee4zxvQ+D8FdkuGaIS+TEpqkAAmAyARgoUNKdvqyknUT0GEQfJciOeZXmjzt/0dU3xXmlUYryFCnaUPf3ZMwXVUPjQQD6AwHIo5rqvzy17ZlX5oJjsASOCa1PQxMYaTpjCQMfUeiHyfDRISj8nOxfGCQcoACzyXIH9f0+EG1RpV9DpbUc6W2vdTyVHJdzZSkIDtRxFfPC5juI3UJidDDi+a2CdZDKhth72NBdUMybZijJCIBIt5eWt72+pfvFYgdICRxjE+d229rasuhC7yMg/QQZe1yQCiqT5zKM5BJEhkzAIcR3KQC/JugPmOnhvRu7nhv1+/E45wHg0Fh66us9bN2aiZy7opE8cz+Bl6hzBwYQa6yI/JYH3GX7tu74XTEDpASOCUSoSEPdO4i5mQyfmccpCgWFQFXBbMhw1mrVTqDvppH58f72nudHcYUADMXlEwijaSsbV61g0h8Smzeq7/vTdkxmAeL0OXaZi/dt7nmmWCN2S+DIiVBDSmL1mtiZavB5MF8WKsWFh2xnzaLGGGKC+v4uKN1Hlr+17+Ftj+bOawajJ0EhZyhu6024eOefXXuMKffuI8NrNXNAAHFkjRGR3yPNl6e2bOspRg5SAke+Faq2tiy6wPs/YHySmMvVd2EoRwE6RQAKkDUMIqiTbgVuA+j+VNu2V0b8lmCuhVRkF2/8hIqIv+Au9sx7NZ2ZCicdEyAq8gfNuAtTj+x4otgAcmSDoxmMdcEija5Z0QBjbyHDb1bfBZ7swmRrhaqQMQYEiNNHiHBb0uz5Plp79+cWVm2LZn9rjutiAgCRxrpb2Nobww2Epw0QY4yqPJ9O4/zBLV3P5c9JCRyHTFSARSsCbrHQNoPwKWI26rtCd8NA0TaB5UmdbFXIF1Jt3d/P6QyBOOIwB+OKJlwzzc2Edesk2hj7OAz/C+QATL1ZEcvp0yBqSrVtexVF4kk/EsGRE6Mqz62rM4bvgOVz1HcalpjhQiYURIasgfryoqp+PuUt/HpOqQzEAznMQDGm4aJqTd371PCdRKhQN01Tb9bM67uNSbvwgmIxTBxp4MiJBdHG2AdA9BViikyNW0ACWdn1g/Blyvhf2re55/VhcvkRw30DRT3SGGsiou8S09JwLKehqGuGPM+TTObfUu3df1MMFixzxExkImHQ0yM44YSK6Mrj/42M/TxUyxDsdpOXmVF1YGYyhiHup6L0nlRb172DL74yEN5b0dOjR9RW09sriMdteuOW388/btEPhEycrDkOLuccnco+zXDOsWfXlB931DODbY925sa1xDlmf4erXhs7ySndw4bPnUJFjUDh9qxRca9A6VPJts67DmOdYtqWrIX1J1e7isg9sOZt0zT1SjgbSTZ0xt7Wzt5DqX+YIwUYkTV154F4AzOdrs5lCuQWAiImz7I6d59VP7G3fXtrzjrT2+tQIqCnR9EM3v/d3fsHX9h5j7f06EXsmTWQMKux8E2YQsvfPPW1Lv3Czm8hkeBDxT0OZ3AEDVXWr3eVjXXvZ+YWEBbkiVGTK4nWGAB9Knpjqr3r0/tfeGVvTjw70rnFSGqFZjeN9As7f+YtW5JhYy6EBgs+TPstYNaIIeKTZ0/xjlvyh/QDDz52qMQrOoyBwWhpcZGGVZ9kS19QFyZqTy4LD4lRznWyr9ft3dz9eCg6FL83uxjGPmsNbIq9l8FfB2llqIcUKmYpiFSBPc5HbGBz5x8OhXh1ONbKDd6ppcVFGmI3s8dfUCdBNOzkwBAAIM8acf63kvvQuHdz9+OIx21ohSoBo5CFHbQ1s31tXfcC8lYIniPP2iAjskCAiSgbXmRZ/gVBc006+Cg/HIEBINIY+wZ75lpN+4WZaQNrVFBqX+Xvku3dXw6UzbmRmFPM+l7lmlgNGdzJxlyuvpMwx7GQkBxHho2IrE21d7Ud7LkwhxkwFABFG2PfY8++XzN+BkReIcAgwwagPRD3rmTH9rtDORfoKXGLaVNvryABk3lgZyr9/M577NIlRGzeQgyCqJuck6uSYVYnb0q/uOsu9ISQKYFjesCINMW+y55NaCaTAcgrTPG2VlR/pxl3WWrz9jbE4xbr15e4xYxYskI+AXDmhV0PVhxf84gCbyFrq0M9ZHxrVqCcO/bM8d6yo7eln9/5BOKw6D04G5Y5LIDRDKAmwdGF3n1sTSK0sRcMDBW31Ym5uH9z1zNzsRr4nNFF4nE7uHHL0+akmvvI4XS2ZjlUKQzHGY+LKBETVE9Pn3z6N1CzWtHTU+IchVmlwLgdEl1o7yPPvEv9nCg1OTCCtM1f2f3e5cktj7+aNf2W1vFsilkJ469/cG/6+Z33lC2r2Q3QecRcHqbg8jjcQ8izx9pM6unMAw91or7ew8svy+wvrrkMjDgMWuFHGuvuZM/74JREKc9acW59asBLYOvW/mIKlT4CKJeGHDlnxZtg7V1s+ZwJvOoKIgX0dafuwv72HZ0HQzmfu6bceNygFX5VY90t0wKG736aMnvfia1b+4ESMA4yBcle8bhNPbLjCWNxKXzXMYG5lyAKIjrKkP1ZtOn009ACF5RfLXGOkcCwaG31o411f0vW3lxwHM8Qx/hZ6nX/SvT0pDHHmjjOwvwfWk9/GJe1aPXqqkzZ4E/I8Fr1/bE3umzuh+rTUGoKMyxnbf7mHjjCwaxcE7vAWPqlBvE7hfgxshyjozKJi3d2dfWVgJGzJB3qUBgGIIsblkfTXLGeDDdNAJDQiOK3JSMDF2LDM2nMkvd8rolVjJYWN2913VI2uDvo2aKMQvwY1lp1rpOdf8XOrq4+NB/BwAjeXSMNsb9auHbF0iLYKAXN4Nc6nkqWyf63qXMPkrUeoJkxFHSrvu+TsU3R5Px7856bjmRwEBIJQgLGenQvGXMsRCZPzVQVMmzUyQteWt++b3PP60gkzBGsYxDWQRCLVRLh//q+jYUc+dCuhWA++LWOp5LJAe/t6rtfTQiQjO+TtVdGm2J3B+BqnvFmPnMHHPG4QUuLi7xU92XybGOoZ5hJdyQmqGA/k/xpUGUPk2XrEYYKBhTjceDjCCASwaVcUXaUkrwFwOTtlw+eos7YurU/afe+XZz/Y7LWG1NJJ7KayfhkzPsjjbG7sG6dhACnIwscWQW8oe5atvaGsCTMZAp4EF3LzCJy3d627q1BACEmA0Y28laL9DgwOv98CV/0PSqiBFyG+novTNoqHoC09u5PtXVfqb58jzxrJxCxMuzZa6ONsTvQ0uJmEiDFr5CHCni0KXYOQK1QtSikFExY/l4z/heT7V2fKsDzHQCjvn7+IpNetL8844BKAH3AflZiVjAPLU6R0b+f//2oKQ/O1/BfGudcFSHMD//oD87TCiF2ZU5M2vRjyasH4MEnALqwvr7ar8g8BaKjiQjw5dJ9m7oeKLLogOzGrdHG2N1kzdXjKunQDHnWQ8bdvK+96+9mKkOzuMEROOY0Eq9fTH7mcTAvg3OF6BmOrDXi/J+n2rsvKaAaCAPQ6lWrqiWqD0FxqgL+0PioBF1fJhzDsMXrsAcZXbg521lJRxV/przZyLsnAJAjZlbn2lNVA+/EOVdnptUpKXSchRvNZogElh/ffyDZ0X1pERaIyDW8iTTG7mRrPjihFcuzVtPui8lNXZ+aiQowxSxWER6KBwGFmfS3yZplGCrLOZEwFSjgIs9jf9nVACivGPPYvxMPfsdVyrfI2FUA5hNRFRFFg4OriXnBOEd1eCwgpoXDjzHOJa4m4qq866pHfBd8Hxzh37QIkEoh+Qw2PDM4HDhToF3xsFUtloftm0l9J2TMJZHGWFMolhRTSFF23jjV3nWd+u6OPB1Ex1TSy8wnqxpjXwze5cD6LBYvOLLZZI2xz7NnLylQAQ+SMhWDUHlPauvWV0MZdHzLVH19WCi5bh173hWayfihvlIkh2TIMOD0M0HYRMIcaOtiEZyGLEygGrQW0c8V6UrIAsQk27v+Unx3c+hJd+MBBNb8fVVD7ObAiz59HaQ4Aw8TMFjf6yJNdQlj7L+pK9gD7sizVjP+DalN2384aeh5PG6xaZMfaVz5p8bY29UNq1916A9VCSqSy6bURd0fQk2CQ1FhenTiiYzeXik/vuYdZPic0BRuIeLIsyfbY5c8nXngwS7E4xa9vVKM6yK9YeeG8mU1IGsvCOsBDLfiETGc+FTmNXjHHbUoveHB9eH76NznHKFcXHluXR2B71IRAQqooqfqU5m1kvHvTm3e/rVJlctmcGgBW05k7lIRBx1SAovgkKDbkw7Ad9djHQS1tTPUp4NkxI5L6kSY+eb5Z9ceE44bFx0HaQnisfa1da0T5z47IQdJZ3y23o2Rxti/orXVnw4HKbYBINRCF61eXUWGWoioEiKTGw4UgQc84x6vrKQPhwt/YpPtOuii1adUgegHxFQNBed1ey0CrgEizxiIfCb1yI4nEI/bAxWnhoxq2DNqHYgoGTqaPXs3gnq4xWiwUbS2OsTjNtXWtU59/3MTi1gZn639WLQpditaWtxUHYXFJVbF4xbf7HXmhMV3s2fOU7+gLkJBU3joHvL9S15/ePtOnA8KS8VMwDVA9qSltxDzxercQGgrClsDkAPgAJWhz/IOzflCBAQ3/BpMfO2Yx4hrFRkwkfruV6mO7hvyTJMHRqtXE3p6tGxpTTUxvQ+SVxs4l3VnTyk7bsnS9Lfv+yESMOhB8VFvr4aVFn9dtnQJkWcvQCBhjCFiOZ8871xv6VEnp+++77/zrZNzx5SbdfStiX2CysxNhUfawifLVnx3Zaqj+4dTMEdyRWPtUuZ5mXKBJ77PKAtNr+nQJFsBQMLPVIf5KXIDyBzkGqRHmHGz13Le56KUvU/eBCrSpFm/h4oQVEnnGbNvsPwlbN48gJkKDgzNm5GGuia25mH1RUYVOsiaRDPutmRH118HXCQMOSk2KSM02kQb6v6erPli2Bp6DO4Q+EE049+btIv+PE9slOIHR7igq9bELlHLGyDio9BI2zJrJeNuSrV3fbKU4lrYOEca6n7E1lwxLmcOAQJf7t63O/MX6OlJF23p06Fi1tcz89cDHXUcgFjrwcmP90X6EqFJfEKAFAM4GIAsWHPmCY7doyA6ClJA8bXAMmXUdw8nj11+AQBMw+lDKG5H6Mw1yswCozF2PVvzdc34EztTh9KI2wC9PtnW9XQ+9ykqkISNPaMNddeSMXdNBhD15YFFds+VvUFzoXEBcqgXBmWjQSN/eOphNqZBfX9yPUNzesZO36c3D2zufAlHdm5GIRuQLlhz5vGO3TYQVYXi3eSc2Vor4vaQ8meTdvfXct2q4nFbVA0+swBpXHkd2H4DIgqFjis2+v6vOcXv3NvZuWe8lNtDq5CHfojIAnszl+WqhkweUEgQMLH4elX/5q7OvPq1JRpvA+rpEXvCkvvY2BUFheDkKelENJ8sX+q58kTZ8ccMpk9a/DRaH9ufV7+WEY8bnHgih0r/rOVYjEsvvxy2Q3h0q11W8xwzXQkiHlWnN+sH8ewbxZMLvTcs+VHm57uSofFBi4NzZPWMxrr3w5jvqC8+CIWnuqb9T6c2dX+hpGcUJpNXrqn7qCmzt02zNYBm82LADHGuF0r/pQY/sYTf7G3t3DP+PMNgV5xwfqtg3UHopz6kg1xFRN8BUDFm3k8uo1CeNC596Z5NT/SOLLJBhxIY81evWGXKbQdUK6AojM0HHvD7kx3dVxUEjAQMkCjuBTxbokkYuFnVsOJkIbuNCPMnEKe0gDUR9FbP9kEUAZy+DGCHknYx4XcQfkac/4JU6O7+1p6do94rHreoaQ0cerMFlKEN4a1s+L8BRMYHiLEq+jygFyXbun6bb5k7FOAgALS4YXllmsofIeY3hX2+J9UzyDCL6rPGoH5va+e+AhTWYsiPPuTWqWhD3c/J2osm1Oeykkch2ZUBSAREBkRETLnrVRQQgaruIcKLAD0JaDsLte5durxrmJl9NpX7vL4sZPknAKIYs2ehZsh6nviZB1Lt3Zfmc4+DD44htvdttubqgvWMIJwiQ+LW7uvY/hiam3kSjzEDkEhD3VoxNN86UogyLAI3W6BxBe8fBKeHtZF8OCIFkcBR+BlCP4dSqKUN833kFDhVwjDJ0Adgg/MUBBpaBI5FoOrDs2oHtHfvlq7nZhTMhVdoURABojsVOo+tqZ5iX7+gq272uQNgMSgADBEBBKhzgGqPKn4G5vtTbZ3tI0E8uwAx9wO6CG5M8AsAKHFdqm1bT3bt0KEARmXjyhuM9W7VjJuSnqEZ/4PJju7/nFScyi2MFZ8gW3aTigxLlijEfjpdljiV3yAC1InvlM7u7+jcNmMWt3D3q2xctYIJj0HVw3gJYtlyN747T4lfJ6YfMNNpQTV01Wl1h82BJoz6DQBoiRlgAoJbb4HqV5O7Br6LZ3I+B8y4xTHb8m5N7EwxtB6EYyAqyA+dGrJg/W2yvfuW7DUHL7YqkQi8mWtWNDDxvwYOKEwloPDOgoAR/k5Vw6qLwfaL6jsHp05FpNAD0zym9BvOZYL8JvlYf0fntjCPYiYWBqEnQQH29A5iqgjW5zjA8KxR378n1dG9sa+9cwdn0mvUua+BicPOVjJm7FIhz0HgUPSyAKBORDO+r6pKzKvJs3dF31C5JbI29k5kQ2lmOp8k7BWyd1PXb0RxIam+FlqvdAw4NwAAalr1YIpVDEAr18SWMOMxYl6mbozQhdEP68iyUed+k9xf1oSTTx6cUEYNd8zqc1adKB62AlgIVUWxBVjmdmv5Zaqj66IZlb1zyujKj5sy71/CxqBmTL0h0BNekYxb1ffI9l3ZcAwACGX1fyTQhSDKikWBADoklkx//SgEUIUxhggQkV+I0CdzG8VM6yKhHyTSUPdN9uwHhomZoT6rTrqSx3WdFRoLDoqfI4iBufZaVDz3xPfJ2LMKUsDDgEJV7GF1Fw1u6dwV2s/Hz+irSTAAz5tvfsqGTg3ly2LLWVEQK4B+Q3r54PO7dk/yXlMTp77Z6yJNZ9Qy4z6I0rgdc0OAIiMfTT3S3ZHHkQkJmPQDu36ffn7n3fb4JW2kqARwMnm2jJiHIpcDjpIfRKkAIV+3GhdAFIJMVCAibOwpBP1A2bJjXktv+PWj+ZvqjIz6aacxentRfvzRJxDzpcMMD0Opy6Zi7+I7Bl98ZQAAzf6Omg0O+8UPPkued4n6BWX0ZcHBUFy/r2PH7xCP2wnFjrAHYHSB+RJ7fI76kg7ZpxTXoT5ZNiTuH/a2dT876XtNhbLilLivEZvyCcUpa636bmNyc9e3s6JoDrxDdWipr637V8m2znepyJmakb8T59ZD9Y8AlDxryLM2d1hjyDKDiHNJSKoOqn7AKcZY6KHopb7voDqfLf97tDH2Hzj33HkzKmbV1CgAUdHfB+MyooFnMFYLACzKPpmdVWAE7NGPNtZdBjb/WGCq65Cekfa/lOrovr8gPaOlxUUbY9eRZ29Q3wGGy4rOtKoKspY1ndmQ7Nh+64yFomfFqZYWP9pQ9zHybNNk1ikVSYvRjwIQtLSMnpNsOEUiYVDboql1258E8CSAmxc3LI/uZ+8kcrycxC0FUS2gC6FYrKAoEY5WoIqAKvKsyb67OglEs6xFa7gp2QBQzfiOPPuhKgzE0mvOfM/+lpbemXT0EkxmXI5GMMrGTMfAMh09Q6qb6k4WpUdAtDjIH0ChAYWtyWOXvzWYqAnlTwKg8xqWH2uo/PtEqFINLGCUdVoNTQAhKBFCNHQ/Dc/R0Yw/b3fJ3if7WWCJQShGDHOsjb5/eG4gSvQbZ965Z9NvejFz8WAGgIusWXk6GbMVquUTWqc8z2gm84VkR/enp7DwGPE4h57uCZ/5DfX185PzXKUht0xFTxHwuQA1ELQ+cLoJQp/DeM8YOufkJYgkkh3bNx0wQLKBl011CWZzn/qSbxDK1gwesINu+e7HdryAwK42S3pGIsHYtcWL+NXtbPisghKXFAJDBMVLzmTO7m/t+WPBC6i+3sPJJwtaWjSsJhKy0pb8ERpd2S97TssIcCRAwz3rLUP3GPZZ3t9j3jvv3F1xmoVQl2xbaYk21D1M1jRNMNaBHif67Dzrn/FKzYqBaSq+QY7HQ3EeYRma0KpV2bhqBRGuZOAaGD5VnSBsWmPGBLFho4oU+ZrYt7lrwwEBJGuoaFj1OePxP47grAoigsouJpy+t61792i5a4Zty9GGuq9TmXd9wRUKAQcmFudf2Nex48EirKM0cwt6pp19a2I3Upm5ZQLrVF49L7kq1d55/yyNL+UZCIYAlLeol8RrI/vT9joY+gcyfLT6buwQc1VBYADw1blEatP2/85anaZlFAqcor8hNmeoy+Mc2egLJ92p45afGY7JLIAjP/kkyBuYWu+MdOZ/pzZt/+dp7hJzpaXCzAAjjBKoPmfVic5DNwHzxq06H4qrkvE3pDq6LzskG08zGA/FOTuv89fWv8Gq///AdF0YdjIa2Ln0BIj6LpHavP3+Ka4NQm2th56edKQxdj0b/voozhqsPSMZ/+5UR/c12bGZWWtVaPWYf27dWUT0lQJzwIdK6vju+wcAjOyimwvHzOzQYWi4Y/kaM0cmKEahYYWRPhYbpL7Wthz8mLN1kJy5OB63/Ru3vryvrfN6cXoVCH8ga8yootEEhqhCwWRNS1XjyndnHXsFcAsLQNHTk46uib2diG7VscNHCApS4p/mi8czudMygjqsVZmKzGPMdIo6LcDRp0LGsIg8U66DZ73W8VTfDC+iw5NyKa+xD7Nnbp+QQ2e5hu/+IdXe9U9FFOafE3eqz1l1onr4LgyfO2bJT4UEnhGCiHtnqn1MDhI0UEUCWa4Ydoz6BAGfUYRAGx5LFOR7iLxqB8tO3b11696s2Esz/ZLRhrr7ybNXTij7Dt/pBcwOKucl27oeOYz1jJkVT9ZBq+OrThCHLkArxw35D+RpEpHfpdzrMVzy4uBByauYhih+dCxWORCle2H57WOCPYgEBogEqlcl27t+jNraMixZImFWYm7dLFy7YllG7DWk+iHyzPHqu3yr1ChxXn1/XbK9+7P5649m8uWia+o+S2Ves2YyU9IznO/f0Nfe/ZUCdjTG3OEoOtuLKdJY9xO29vJJlHCfrLGS1qtSm2dNCZ8xTgiAI02r7mDD140NEAgYBCIfvl6V3NT1k7xxqZif3h1nxp8T4Qoypmpyi5gxIvJUZRL1O7u6BvKlFpqpl4o21P0JWfNDdVOoHBJE2t6b7Oh+X8EtAo5Uq9SQiTmolN5Ydw1Z+5+TWqcCcepHqfaud8wBrjzUgrkpdhsb89FxOQgzB4sedyjwEhEtU8UFxHwKMSEPFDweRwUBxMyimaZU2472cN26mbHuZAP9VsdOch4eJ6LqggL9Qj0DIr8tt/5Zr5zf0491ofw3AQDnN6w6wxjcqqKGghwC6PBaqQpV0FBugYzYxUfnYRAd2OJV5bxnUAomTiD60vwUPrSzq6t/BjlJoNetXbHUF9MVFkrAOOOtQaMDGmDyYnvbHsvmi0jRbygJMFrgIg2xL7Nn/mYcfSqIAbF5RicRQDQbaj9++U9VH8yWmKAZ/7rkpu13jbVx2AN6iZ4EoXZHmbO4hw0vKNA6pSBSVU2z0/e+0t6TQs1wxI5aELUtWt1Ut9Cp3kdsTyVI7rWpKGZz2MCDrIUbTP/lzq7uvhndreOBGTTj+CvsmQUF+DSsZPz/v7f9sWfnkC4XpNAmEibV0vK30aa6eeR5fzmGqE4Iw03yNrqhRKtxxgQAgnbb8hpErk1u2v6TbOjNyNPNAUyUxfr1LnrqMbdzmfeOKfgzArOtcx9Obur+aXCf3okqoRt8s9d5y475HlvToBk/E9QfUYGoFtEBqGaIjdGMf0+qo/szaG5m3H77zOzUiYTB+vUu2lh3DXv2U5OMt8AYAydPpKoGrsHVf624/fa5JZL29ACJhElvePBH3tIlp7Jnz4ATf4QZlsIgR56AU2i2AglZyxREAq8nP/OuZMf2zdlxnXTTm7oCvvKDVObdOVVHn2b8byQ7uv+i0Iy+SEPdJ9mzX5hm5YyDRdn8iFfFaV3fpq5XZlCMYQBa0Vi7zIPtBKgqtDSOIzbAwbAR313Yt6n7V3PYAhiEqfSAoi/HWsiYP53CGsjmuVuyJhC5FL8k6Jf2tXVtGGEEwEyBwwBBiwD2+BGIlgMFVQ5xZI1RX7qSVf2rET3TnzCuJ3zwysaVFzGbDWFqo0GxesGzlre0//6+Td3fndEFOVTGM7BO+QUo4Rl3T6qj6+rDwDQeWCgvPaUsuq/yl+Rxk2b8TCg+8TDDRxDgKfkpuer7GRDdr2JvS3U8vjHv/Ek3LprygzY3Y8lDLfP3+/ZRMJ9eYIGw7K7aB5Gzkx3dT2HigMIgondt7CRR2gxgMUQ0zD/RotvdCD5ZUya+f2+qvSDL29S5dNPKPyPj3T3JzpnV55JlGV35+pbul+aIEl6Q4Wdew5nHWpIfk+WzoBpUOskGXWeLOWQtVdBtRPiBKP9XWDQhVPaDvJ8p65KTnptz9MVayDPvKrhySKgcOifv6WvvvG+S3YwAUOWa2FHEaOcyewp8Kd6oKUW4Q7mXyfkr923u2YOZ8/AzmoHKjSuX8CB1g3jxBNapXAddGXSfTm3qPNwK3gWb6aWnlEdTlQlVfR9BVwG0BEAZCEkoniTFT2Bow76NnY/m5qAZjB7QJG22DwAcQ3rGxynITS5czyjzrA5mvprc1P2RQv0ZlWtiNcbgLPFlQNkUb+9C8tWaCpJB92LykW2/xUz6NoZCRL7Hnnn3ZNYpGGMg8mTSzT8Ll2wuPk/4zBgGh94nfkJFNFN1AhtUMuSV3Rt3vDDGmpXpck6a2iTVrSXDD0FyvoyC9AxxsiV1rL8WWOGKrkL3bE7eDIhTkTV172LPtoTpxXbCsTbGuLmvhE8+xoFopGMu+hmsqFgIOBgAomefvRDlg4+D6PhRdX8m1DM0SeLq93Xs+N3IWqQFDcJcofEma3pkAEj07NMXoaxsO4hqJhGnsuHo96Y6ut93BMWnUWjRwoRO5GlSIWG/jNZWX739d7GxxxcYUBh6wdlKRj6U3BQWSFg3JflXj8gAxDCoEABpWdk9bPiYSZyrCiZS55JW/U/jUIWjHzqNT0NgzIqSMxFrN4GfIdbMnr1iSgUSAi/kTalN3S2lSuhTEKUCzqqRxlX3sDUXTxp1kAvF0eY9m57oRTxuirBF2ZxlSxMr4I2xK8jwj9SJK1zPsEad25g8dvlbsGsXFWW7rGLjFmGGXCRefxR8/y4eL2x7DJ1OfelMDnpn4+StMqvVy48w4nEnq7XVr14bOwlE39RAxyikRZiCmdW5Vy38P0NLi+D880uTNfamxGFNJs5myEUbVr6NnL+5IGAMAURV9ca8vOrSWM8i5wgU4Wef5Ui5/zBbOrfgdNcgcYng3JXJju4f5co6JhI8qjLHkUqBJWWYLlXddFa9qPs4Md4HEApryRCKrpnMN1Md268tJYkdDHAMVQ75d/K8/zWFxKWgsoXv35eqGvjAkoEy75XWnr7STja2yFotu5eJyvkQfh+YLiTDpL7L+iUmDfkHM0F1p+P0Wf0bn9yZ25xKNEvgCIFR1bDyanjet6cT6KeK3SAIQQcBeg3AHqi+qoRBBfaQUjZfMVv4THP4oVFOK5rEUpH3F+VfSyClcd5XR5w71vlD5xEk6K2hI4snj8gRyau4GlwrINGc9KpgEKoJWAjgNAAnkjHzgFwlwEK5c1DCyLAV51/c1779FyWuMfvgYCDs6QBsBnReQQr4qDvSsP8TYdbKY81VCmKCBJAgv2DCxJyxxKkyz8pgptQT8SCBgwDQ0RfF5vX3YwuYawvuODrxjp7fwKREOS6VyxycWr8bhaMya8XPfCnV1v2JEseYXQpEpuZmwrp10tenX2XP1h5g3sRw8WTGKwAdkSQAlDxjNeM+l2rvbs7rYVGiWdvFsgUSmmI3cnnZLbI/nUsnnBK7L9EsyWDqwEGLYxX5dKqt8wuz2miyRDky6OkBACpfWrNHHfYCehJ5dgExc9DoMWx5NbyQQYkOBrdQFbLWAPq6iF7b1975H9n05NLwHFyFHABQHV+1QJxeQUTvVtW3kjHzgvyqsLIDVADikWX3SzRTnCJoB0Ym5Ba++zl8viH5yLbflpTvQweOUVlS1U11JyvocoAuE9XVbHhx2JY3zMnNNVKcrpJZojwuARCTYQ6y2dwOEvqnfR2d3wGAkvJdBJwD2Yy/EU1K5sdrj2EpOweibyXV80BaS8Z4gbdCA3tUUMh4eF/q/CI6NMw6duTyhvxmOUQGTETMWRPvNiX9Sor3fRutvftRYL5ziQ4OOPKJw5D1UdlUVQ0r3ujI1jPpWRCcpdATCHQCmMqJeYSrLNvnHnPMqqtTGKrCR5zCBvYAsg7A34PoVxD3g6S3/edohV/iFsUPDowSuwCMOWG1tWULF+IYx94xcDgV5BaK0okgnE6KSiWKEFAJRQSAp4TKgOXkgS6nx9BY5RvzqhRmV20+0mjIU539Puh+RwBlW0fmeeTzbMw69EfuvOy1lKtskT1VxxvIYb8xxB1CzzkxAf0KJInwsgqeVWCrMfTIvArdsfMXXX25m5WsUXMOHKO5SiJB2LWLCukTBwCor/cWl6cqfK/C+PtdOQCQZ3PXqROCyJjPpBVDn9N+Hlo0zJq9JnsO7WdFZXi//JfNv26cew/XBOblfd4X/NZkA5r9DWYlw5p9Bi3z2XNmcK/ZNxCKS8Mp2zW1BIrDAhxj3StIWXxoRE++FsxkCunhQCM3llI/ksMcHLP9ezSOMjCuhDPG72mBz6UH8Kw6Q+eU6BDT/wB8kppKDnCkzwAAAABJRU5ErkJggg==";var Ae='Jost, "Jost Fallback", Arial, Helvetica, sans-serif',ns='Inter, "Inter Fallback", system-ui, Arial, Helvetica, sans-serif',Ht={teal:Pt.teal,green:Pt.teal2,mint:Pt.sage,lime:Pt.gold,ink:Pt.charcoal,mute:Pt.charcoalLight,line:"#e4e1d8",bg2:Pt.ivory,white:"#ffffff",amber:Pt.goldDeep,red:Pt.rust};function Si(s,t){let e=document.createElement("canvas");return e.width=s,e.height=t,[e,e.getContext("2d")]}function ss(s){let t=new jn(s);return t.colorSpace=ke,t.anisotropy=8,t.needsUpdate=!0,t}var ce=(s,t,e,n,i,r)=>{s.beginPath(),s.roundRect(t,e,n,i,r)},Dt=(s,t,e,n,{size:i=20,weight:r=500,color:o=Ht.ink,font:a=ns,align:l="left",base:c="alphabetic"}={})=>{s.font=`${r} ${i}px ${a}`,s.fillStyle=o,s.textAlign=l,s.textBaseline=c,s.fillText(t,e,n)},sS=(s,t,e,n,i)=>{let r={Paid:[Pt.pillBg,Pt.pillFg],Due:["#F4E6DD",Pt.rust],Sent:["#E2EDF2",Pt.info],Overdue:["#F2DCD3","#8a3f1f"]},[o,a]=r[i]??r.Sent;s.font=`600 17px ${ns}`;let l=s.measureText(t).width+26;return s.fillStyle=o,ce(s,e,n-15,l,30,15),s.fill(),Dt(s,t,e+13,n+6,{size:17,weight:600,color:a}),l};function sg(s,t,e,n,i,r=Pt.pillFg,o=Pt.pillBg){s.fillStyle=o,s.beginPath(),s.arc(e,n,i,0,Math.PI*2),s.fill(),s.strokeStyle=r,s.fillStyle=r,s.lineWidth=i*.16,s.lineCap="round",s.lineJoin="round";let a=i*.5;if(s.beginPath(),t==="check")s.moveTo(e-a*.75,n),s.lineTo(e-a*.15,n+a*.6),s.lineTo(e+a*.8,n-a*.55),s.stroke();else if(t==="doc"){s.rect(e-a*.6,n-a*.8,a*1.2,a*1.6),s.stroke(),s.beginPath();for(let l of[-.3,.1,.5])s.moveTo(e-a*.3,n+a*l),s.lineTo(e+a*.3,n+a*l);s.stroke()}else t==="sync"?(s.arc(e,n,a*.75,-2.6,.4),s.stroke(),s.beginPath(),s.arc(e,n,a*.75,.55,3.5),s.stroke(),s.beginPath(),s.moveTo(e+a*.95,n-a*.25),s.lineTo(e+a*.7,n+a*.3),s.lineTo(e+a*.3,n-a*.1),s.stroke(),s.beginPath(),s.moveTo(e-a*.95,n+a*.25),s.lineTo(e-a*.7,n-a*.3),s.lineTo(e-a*.3,n+a*.1),s.stroke()):t==="bell"?(s.moveTo(e-a*.65,n+a*.4),s.quadraticCurveTo(e-a*.6,n-a*.8,e,n-a*.8),s.quadraticCurveTo(e+a*.6,n-a*.8,e+a*.65,n+a*.4),s.closePath(),s.fill(),s.beginPath(),s.arc(e,n+a*.6,a*.2,0,Math.PI*2),s.fill()):t==="pound"?Dt(s,"\xA3",e,n+i*.36,{size:i*1.1,weight:700,color:r,align:"center",font:Ae}):t==="horse"&&Dt(s,"H",e,n+i*.36,{size:i,weight:700,color:r,align:"center",font:Ae})}var Hf=[{no:"INV-0143",to:"M. Hartley",horse:"Northern Lark",amt:"\xA31,870.00",st:"Paid"},{no:"INV-0142",to:"Cobham Racing",horse:"Copper Key",amt:"\xA33,240.00",st:"Paid"},{no:"INV-0141",to:"J. Okafor",horse:"Silver Tide",amt:"\xA3860.00",st:"Due"},{no:"INV-0140",to:"Fenwick Syndicate",horse:"Hollow Oak",amt:"\xA32,415.00",st:"Sent"},{no:"INV-0139",to:"R. Patel",horse:"Blue Lantern",amt:"\xA31,705.00",st:"Paid"}];function rg(){let[e,n]=Si(1600,1e3);n.fillStyle=Ht.bg2,n.fillRect(0,0,1600,1e3),n.fillStyle=Ht.teal,n.fillRect(0,0,250,1e3),n.strokeStyle="rgba(255,255,255,0.85)",n.lineWidth=3,n.beginPath();for(let d=0;d<6;d++){let f=Math.PI/6+d*Math.PI/3;n.lineTo(56+Math.cos(f)*21,58+Math.sin(f)*21)}n.closePath(),n.stroke(),n.save(),n.letterSpacing="4px",Dt(n,"C-GATE",90,69,{size:28,weight:500,color:"#fff",font:Ae}),n.restore(),["Dashboard","Horses","Owners","Invoices","Reports","Settings"].forEach((d,f)=>{let m=160+f*66;f===0&&(n.fillStyle="rgba(255,255,255,0.10)",ce(n,18,m-34,214,52,10),n.fill()),n.fillStyle=f===0?Ht.mint:"rgba(255,255,255,0.35)",ce(n,40,m-18,20,20,5),n.fill(),Dt(n,d,76,m,{size:24,weight:f===0?600:500,color:f===0?"#fff":"rgba(255,255,255,0.72)"})}),Dt(n,"December 2026",300,86,{size:46,weight:700,color:Ht.teal,font:Ae}),Dt(n,"17 horses in training \xB7 9 owners",302,124,{size:22,color:Ht.mute}),n.fillStyle="#fff",ce(n,1180,50,370,60,30),n.fill(),n.strokeStyle=Ht.line,n.lineWidth=2,n.stroke(),n.fillStyle=Pt.meadow,n.beginPath(),n.arc(1212,80,9,0,Math.PI*2),n.fill(),Dt(n,"Synced to Xero \xB7 2 min ago",1232,88,{size:22,weight:600,color:Ht.teal}),[["Invoiced","\xA348,260","+12% on Nov"],["Paid","\xA345,120","94% of invoiced"],["Outstanding","\xA33,140","3 invoices due"],["Next run","31 Dec","Invoices go out"]].forEach(([d,f,m],x)=>{let g=300+x*318,p=160;n.fillStyle="#fff",ce(n,g,p,296,150,18),n.fill(),n.strokeStyle=Ht.line,n.stroke(),Dt(n,d,g+26,p+44,{size:22,weight:500,color:Ht.mute}),Dt(n,f,g+26,p+102,{size:46,weight:700,color:x===2?Pt.rust:Ht.teal,font:Ae}),Dt(n,m,g+26,p+134,{size:19,weight:500,color:x===0?Ht.green:Ht.mute})}),n.fillStyle="#fff",ce(n,300,340,610,620,18),n.fill(),n.strokeStyle=Ht.line,n.stroke(),Dt(n,"Invoiced by month",326,390,{size:26,weight:600,color:Ht.teal,font:Ae});let o=[31,34,36,39,43,48.3],a=["Jul","Aug","Sep","Oct","Nov","Dec"],l=350,c=900,h=420,u=58;n.strokeStyle=Ht.line,n.lineWidth=2;for(let d=0;d<=4;d++){let f=c-d/4*h;n.beginPath(),n.moveTo(l-10,f),n.lineTo(880,f),n.stroke(),Dt(n,`\xA3${d*12.5}k`,880,f-8,{size:16,color:Ht.mute,align:"right"})}return o.forEach((d,f)=>{let m=d/50*h,x=l+20+f*84;n.fillStyle=f===5?Ht.teal:Pt.sage300,ce(n,x,c-m,u,m,[10,10,0,0]),n.fill(),Dt(n,a[f],x+u/2,c+34,{size:19,color:Ht.mute,align:"center"})}),n.strokeStyle=Ht.teal,n.lineWidth=4,n.beginPath(),o.forEach((d,f)=>{let m=l+20+f*84+u/2,x=c-d/50*h-26;f?n.lineTo(m,x):n.moveTo(m,x)}),n.stroke(),n.fillStyle="#fff",ce(n,934,340,616,620,18),n.fill(),n.strokeStyle=Ht.line,n.stroke(),Dt(n,"Invoices",960,390,{size:26,weight:600,color:Ht.teal,font:Ae}),Dt(n,"Made from the yard records",1090,390,{size:18,color:Ht.mute}),Hf.forEach((d,f)=>{let m=470+f*96;n.strokeStyle=Ht.line,n.beginPath(),n.moveTo(960,m-46),n.lineTo(1526,m-46),n.stroke(),Dt(n,d.to,960,m,{size:23,weight:600,color:Ht.ink}),Dt(n,`${d.no} \xB7 ${d.horse}`,960,m+30,{size:18,color:Ht.mute}),Dt(n,d.amt,1390,m+2,{size:23,weight:600,color:Ht.ink,align:"right"}),sS(n,d.st,1410,m-6,d.st)}),ss(e)}function og(s=0){let[n,i]=Si(512,320);i.fillStyle=Pt.ivory,i.fillRect(0,0,512,320),i.fillStyle=Ht.teal,i.fillRect(0,0,80,320);for(let r=0;r<5;r++)i.fillStyle=r===s%5?Ht.mint:"rgba(255,255,255,0.3)",ce(i,22,30+r*40,36,12,6),i.fill();if(s===0){Dt(i,"Horses",100,44,{size:26,weight:700,color:Ht.teal,font:Ae});for(let r=0;r<6;r++){let o=74+r*40;i.fillStyle=r%2?"#fff":"#f3f1ea",i.fillRect(96,o,400,36),i.fillStyle=["#8a5a32","#b8b2a8","#3a2a20","#a0522d","#6b4a2e","#d8d2c8"][r],i.beginPath(),i.arc(116,o+18,10,0,7),i.fill(),i.fillStyle="#d4d6cf",ce(i,136,o+12,140,12,6),i.fill(),i.fillStyle=r===2?Pt.sand:Pt.sage300,ce(i,410,o+10,70,16,8),i.fill()}}else if(s===1){Dt(i,"New invoice",100,44,{size:26,weight:700,color:Ht.teal,font:Ae}),i.fillStyle="#fff",i.strokeStyle=Ht.line,i.lineWidth=2,ce(i,100,64,390,236,10),i.fill(),i.stroke();for(let r=0;r<4;r++)i.fillStyle="#dcdfd8",ce(i,118,90+r*38,190,12,6),i.fill(),i.fillStyle="#a9b3ad",ce(i,400,90+r*38,70,12,6),i.fill();i.fillStyle=Ht.teal,ce(i,360,250,116,34,6),i.fill(),Dt(i,"Send",418,274,{size:18,weight:600,color:"#fff",align:"center"})}else if(s===2)Dt(i,"Fees by owner",100,44,{size:26,weight:700,color:Ht.teal,font:Ae}),[.55,.8,.4,.95,.65,.7].forEach((o,a)=>{i.fillStyle=a===3?Ht.teal:Pt.sage300,ce(i,112+a*62,290-o*200,40,o*200,[6,6,0,0]),i.fill()});else if(s===3){Dt(i,"December",100,44,{size:26,weight:700,color:Ht.teal,font:Ae});for(let r=0;r<5;r++)for(let o=0;o<7;o++){let a=100+o*56,l=66+r*48;i.fillStyle="#fff",i.strokeStyle=Ht.line,ce(i,a,l,50,42,6),i.fill(),i.stroke(),(r*7+o)%5===1&&(i.fillStyle=(r+o)%2?Pt.sage300:Pt.sand,ce(i,a+5,l+24,40,10,5),i.fill())}}else{Dt(i,"Owner updates",100,44,{size:26,weight:700,color:Ht.teal,font:Ae});for(let r=0;r<4;r++){let o=70+r*58;i.fillStyle="#fff",i.strokeStyle=Ht.line,ce(i,100,o,390,50,10),i.fill(),i.stroke(),i.fillStyle=Pt.sage200,i.beginPath(),i.arc(126,o+25,14,0,7),i.fill(),i.fillStyle="#d4d6cf",ce(i,152,o+14,200,10,5),i.fill(),ce(i,152,o+30,140,8,4),i.fill()}}return ss(n)}function ag(s=0){let[n,i]=Si(600,848),r=Hf[s%Hf.length];i.fillStyle="#ffffff",i.fillRect(0,0,600,848),i.fillStyle=Ht.teal,i.fillRect(0,0,600,16),Dt(i,"Invoice",48,104,{size:54,weight:700,color:Ht.teal,font:Ae}),Dt(i,r.no,552,100,{size:26,weight:600,color:Ht.mute,align:"right"}),Dt(i,"Bill to",48,170,{size:20,color:Ht.mute}),Dt(i,r.to,48,204,{size:30,weight:600,color:Ht.ink}),Dt(i,"Horse",340,170,{size:20,color:Ht.mute}),Dt(i,r.horse,340,204,{size:30,weight:600,color:Ht.ink});let o=[["Training fees \xB7 31 days","\xA31,550.00"],["Farrier \xB7 new plates","\xA395.00"],["Vet \xB7 flu jab","\xA368.00"],["Transport \xB7 Kempton","\xA385.00"],["Race entry \xB7 Kempton","\xA372.00"]];return i.strokeStyle=Ht.line,i.lineWidth=2,o.forEach(([a,l],c)=>{let h=300+c*70;i.beginPath(),i.moveTo(48,h-42),i.lineTo(552,h-42),i.stroke(),s===0?(Dt(i,a,48,h,{size:24,color:Ht.ink}),Dt(i,l,552,h,{size:24,weight:600,color:Ht.ink,align:"right"})):(i.fillStyle="#e2e0d8",ce(i,48,h-18,180+c*53%90,16,8),i.fill(),ce(i,452,h-18,100,16,8),i.fill())}),i.beginPath(),i.moveTo(48,650),i.lineTo(552,650),i.lineWidth=3,i.strokeStyle=Ht.teal,i.stroke(),Dt(i,"Total",48,704,{size:30,weight:600,color:Ht.mute}),Dt(i,r.amt,552,708,{size:44,weight:700,color:Ht.teal,align:"right",font:Ae}),r.st==="Paid"&&(i.save(),i.translate(430,790),i.rotate(-.12),i.strokeStyle=Ht.green,i.lineWidth=5,ce(i,-90,-34,180,62,12),i.stroke(),Dt(i,"PAID",0,14,{size:38,weight:800,color:Ht.green,align:"center",font:Ae}),i.restore()),ss(n)}var rS=[{icon:"check",title:"Payment received",body:"\xA31,870.00 from M. Hartley",tint:[Pt.pillBg,Pt.pillFg]},{icon:"doc",title:"Invoice INV-0144 sent",body:"Cobham Racing \xB7 Copper Key",tint:["#E2EDF2",Pt.info]},{icon:"sync",title:"Synced to Xero",body:"12 transactions \xB7 books up to date",tint:[Pt.pillBg,Pt.pillFg]},{icon:"bell",title:"Reminder sent",body:"INV-0141 is due in 3 days",tint:["#F4E6DD",Pt.rust]},{icon:"check",title:"Payment received",body:"\xA33,240.00 from Cobham Racing",tint:[Pt.pillBg,Pt.pillFg]}];function lg(){let[e,n]=Si(640,640);return n.fillStyle="#ffffff",ce(n,0,0,640,640,90),n.fill(),sg(n,"sync",640/2,220,120,"#ffffff",Ht.green),Dt(n,"Xero",640/2,430,{size:92,weight:700,color:Ht.teal,align:"center",font:Ae}),n.fillStyle=Pt.meadow,n.beginPath(),n.arc(640/2-132,500,13,0,7),n.fill(),Dt(n,"Connected",640/2-108,513,{size:38,weight:600,color:Ht.green}),Dt(n,"Synced 2 min ago",640/2,572,{size:32,weight:500,color:Ht.mute,align:"center"}),ss(e)}function cg(){let[e,n]=Si(480,1e3),i=n.createLinearGradient(0,0,0,1e3);return i.addColorStop(0,Pt.teal2),i.addColorStop(1,Ht.teal),n.fillStyle=i,n.fillRect(0,0,480,1e3),Dt(n,"Wednesday 16 December",480/2,150,{size:26,weight:500,color:"rgba(255,255,255,0.85)",align:"center"}),Dt(n,"09:41",480/2,270,{size:116,weight:600,color:"#fff",align:"center",font:Ae}),rS.slice(0,3).forEach((r,o)=>{let a=360+o*140;n.fillStyle="rgba(255,255,255,0.92)",ce(n,24,a,432,120,26),n.fill(),sg(n,r.icon,76,a+60,30,r.tint[1],r.tint[0]),Dt(n,r.title,122,a+52,{size:25,weight:700,color:Ht.ink,font:Ae}),Dt(n,r.body,122,a+88,{size:20,weight:500,color:Ht.mute})}),n.fillStyle="rgba(255,255,255,0.7)",ce(n,480/2-70,966,140,8,4),n.fill(),ss(e)}function hg(){let[e,n]=Si(900,600);n.fillStyle="#fbfcfc",n.fillRect(0,0,900,600);let i=(o,a,l,c,h=34,u=600)=>Dt(n,o,a,l,{size:h,weight:u,color:c,font:Ae});return i("Race plan",40,70,"#1d4f8f",50,700),n.strokeStyle="#1d4f8f",n.lineWidth=4,n.beginPath(),n.moveTo(40,88),n.lineTo(290,92),n.stroke(),i("Entries close Mon 12:00",560,66,"#b3392a",28,600),[["Thu 17","Newbury 2:40","Copper Key","\u2713"],["Sat 19","Kempton 3:15","Northern Lark","\u2713"],["Tue 22","Lingfield 1:50","Silver Tide","\u2022"],["Sat 26","Kempton 2:05","Hollow Oak","?"],["Wed 30","Newbury 1:20","Blue Lantern","?"]].forEach(([o,a,l,c],h)=>{let u=162+h*84;i(o,40,u,"#1d4f8f",34,700),i(a,180,u,"#26313a",34,500),i(l,470,u,h===1?Pt.meadow:"#26313a",34,600),i(c,820,u,c==="\u2713"?Pt.meadow:"#b3392a",40,700),n.strokeStyle="rgba(38,49,58,0.12)",n.lineWidth=2,n.beginPath(),n.moveTo(40,u+26),n.lineTo(860,u+26),n.stroke()}),ss(e)}function ug(){let[e,n]=Si(960,540);return n.fillStyle=Ht.teal,n.fillRect(0,0,960,540),Dt(n,"Month end",50,84,{size:44,weight:700,color:"#fff",font:Ae}),Dt(n,"Invoices go out 31 Dec",50,130,{size:28,weight:500,color:Ht.mint}),n.lineWidth=30,n.strokeStyle="rgba(255,255,255,0.15)",n.beginPath(),n.arc(760,300,130,0,Math.PI*2),n.stroke(),n.strokeStyle=Ht.lime,n.lineCap="round",n.beginPath(),n.arc(760,300,130,-Math.PI/2,-Math.PI/2+Math.PI*2*.94),n.stroke(),Dt(n,"94%",760,318,{size:62,weight:700,color:"#fff",align:"center",font:Ae}),Dt(n,"paid",760,360,{size:26,color:Ht.mint,align:"center"}),[["17","horses"],["9","owners"],["\xA348.3k","invoiced"]].forEach(([r,o],a)=>{let l=240+a*92;Dt(n,r,50,l,{size:52,weight:700,color:"#fff",font:Ae}),Dt(n,o,250,l,{size:30,color:Ht.mint})}),ss(e)}function dg(s){let[n,i]=Si(1024,128);return i.fillStyle="#ffffff",i.fillRect(0,0,1024,128),s.forEach((r,o)=>Dt(i,r,(o+.5)*(1024/s.length),82,{size:46,weight:600,color:o===s.length-1?Ht.teal:Ht.mute,align:"center",font:Ae})),ss(n)}function fg(s,t){let[i,r]=Si(640,240);return r.fillStyle="#ffffff",ce(r,0,0,640,240,48),r.fill(),Dt(r,t,44,84,{size:36,weight:500,color:Ht.mute}),Dt(r,s,44,180,{size:84,weight:700,color:Ht.teal,font:Ae}),r.fillStyle=Pt.pillBg,ce(r,430,120,170,62,31),r.fill(),Dt(r,"\u25B2 12%",515,164,{size:34,weight:700,color:Pt.pillFg,align:"center"}),ss(i)}var oS=2,es=30;function pg(s,t,e){let n=new jn(document.createElement("canvas"));n.generateMipmaps=!1,n.minFilter=Ve,n.magFilter=Ve;let i={tex:n,w:s,h:t,s:0,pw:s+es*2,ph:t+es*2,setScale(r){if(r=Math.min(4,Math.max(.5,r)),Math.abs(r-i.s)<.001)return;i.s=r;let o=document.createElement("canvas");o.width=Math.ceil((s+es*2)*r),o.height=Math.ceil((t+es*2)*r),i.pw=o.width/r,i.ph=o.height/r;let a=o.getContext("2d");a.scale(r,r),a.translate(es,es),e(a,r),n.image&&n.image.width&&n.dispose(),n.image=o,n.needsUpdate=!0}};return i.setScale(oS),i}function aS(s,t,e,{h:n=17}={}){let i=n*.6,r=n*.62,o=r*xo.markW/xo.markH;s.save(),s.font=`800 ${i}px "Inter Tight", ${ns}`;let a=s.measureText("Equi").width;s.font=`400 ${i}px "Inter Tight", ${ns}`;let l=s.measureText("Tab").width,c=n*.42+o+n*.22+a+l+n*.5,h=t-c;s.fillStyle=xo.cream,ce(s,h,e-n/2,c,n,n/2),s.fill(),xr.complete&&xr.naturalWidth&&s.drawImage(xr,h+n*.42,e-r/2,o,r);let u=h+n*.42+o+n*.22,d=e+i*.36;return Dt(s,"Equi",u,d,{size:i,weight:800,color:xo.green,font:`"Inter Tight", ${ns}`}),Dt(s,"Tab",u+a,d,{size:i,weight:400,color:xo.green,font:`"Inter Tight", ${ns}`}),s.restore(),c}var Vf='"DM Sans", "DM Sans Fallback", sans-serif',qe={ink:Pt.charcoal,mute:Pt.charcoalLight,line:"rgba(42,52,53,0.10)",field:"rgba(42,52,53,0.16)",row:"#ffffff"},ng=31,kf=7,vo=13;function ws(s,t,{tint:e,title:n,badge:i,brand:r},o){let a=ng+vo+t+kf;return pg(s,a,(l,c)=>{let u=()=>ce(l,0,0,s,a,14);l.shadowColor="rgba(30,74,76,0.30)",l.shadowBlur=22*c,l.shadowOffsetY=9*c,l.fillStyle=e,u(),l.fill(),l.shadowColor="rgba(30,74,76,0.14)",l.shadowBlur=2*c,l.shadowOffsetY=1*c,u(),l.fill(),l.shadowColor="transparent";let d=l.createLinearGradient(0,0,s*.5,a);if(d.addColorStop(0,"rgba(255,255,255,0.13)"),d.addColorStop(1,"rgba(255,255,255,0)"),l.fillStyle=d,u(),l.fill(),Dt(l,n,12,20.5,{size:13.5,weight:600,color:"#ffffff",font:Vf}),r==="equitab"&&aS(l,s-8,16,{h:18}),i){l.save(),l.font=`600 9.5px ${ns}`;let y=l.measureText(i).width+14;l.fillStyle=Pt.gold,ce(l,s-9-y,8,y,16,8),l.fill(),Dt(l,i,s-9-y/2,19.3,{size:9.5,weight:600,color:"#2C4650",align:"center"}),l.restore()}let f=kf,m=ng,x=s-kf*2,g=vo+t,p=8;l.save(),l.shadowColor="rgba(0,0,0,0.30)",l.shadowBlur=12*c,l.shadowOffsetY=5*c,l.fillStyle=Pt.ivory,ce(l,f,m,x,g,p),l.fill(),l.restore(),l.save(),ce(l,f,m,x,g,p),l.clip(),l.fillStyle=Pt.chrome,l.fillRect(f,m,x,vo),l.fillStyle="rgba(42,52,53,0.10)",l.fillRect(f,m+vo-.75,x,.75),l.fillStyle="rgba(42,52,53,0.20)";for(let y=0;y<3;y++)l.beginPath(),l.arc(f+9+y*7.5,m+vo/2,2.2,0,7),l.fill();l.restore(),l.strokeStyle="rgba(255,255,255,0.14)",l.lineWidth=1,ce(l,f-.5,m-.5,x+1,g+1,p+.5),l.stroke(),o(l,f+10,m+vo,x-20)})}function Gf(s,t,e,n,i,r,o){s.save(),s.strokeStyle=r,s.fillStyle=r,s.lineWidth=i*.17,s.lineCap="round",s.lineJoin="round",s.beginPath(),t==="check"?(s.lineWidth=i*.2,s.moveTo(e-i*.6,n+i*.02),s.lineTo(e-i*.15,n+i*.48),s.lineTo(e+i*.65,n-i*.45),s.stroke()):t==="sync"?(s.lineWidth=i*.16,s.arc(e,n,i*.62,-2.7,.15),s.stroke(),s.beginPath(),s.arc(e,n,i*.62,.45,3.3),s.stroke(),s.beginPath(),s.moveTo(e+i*.82,n-i*.32),s.lineTo(e+i*.62,n+i*.12),s.lineTo(e+i*.22,n-i*.12),s.stroke(),s.beginPath(),s.moveTo(e-i*.82,n+i*.32),s.lineTo(e-i*.62,n-i*.12),s.lineTo(e-i*.22,n+i*.12),s.stroke()):t==="play"&&(s.moveTo(e-i*.3,n-i*.45),s.lineTo(e+i*.5,n),s.lineTo(e-i*.3,n+i*.45),s.closePath(),s.fill()),s.restore()}var lS=(s,t,e)=>{if(s.measureText(t).width<=e)return t;for(;t.length>1&&s.measureText(t+"\u2026").width>e;)t=t.slice(0,-1);return t+"\u2026"};function As(s,t,e,n,{color:i=qe.mute,align:r="left"}={}){s.save(),s.letterSpacing="0.9px",Dt(s,t.toUpperCase(),e,n,{size:8.5,weight:600,color:i,align:r}),s.restore()}function is(s,t,e,n,{size:i=14,align:r="left",color:o=qe.ink}={}){Dt(s,t,e,n,{size:i,weight:600,color:o,align:r,font:Vf})}var ig={done:[Pt.pillBg,Pt.pillFg],sent:["#E2EDF2",Pt.info],wait:[Pt.sand100,"#7d6638"],plain:["#E9E5DA",qe.mute],due:["#F4E6DD",Pt.rust]};function _o(s,t,e,n,i="done"){let[r,o]=ig[i]??ig.done;s.save(),s.font=`600 9.5px ${ns}`;let a=s.measureText(t).width+14;return s.fillStyle=r,ce(s,e-a,n-8,a,16,8),s.fill(),Dt(s,t,e-a+7,n+3.4,{size:9.5,weight:600,color:o}),s.restore(),a}function Vh(s,t,e,n,i){s.fillStyle=qe.row,ce(s,t,e,n,i,6),s.fill(),s.strokeStyle=qe.field,s.lineWidth=.75,ce(s,t+.4,e+.4,n-.8,i-.8,6),s.stroke()}function Wf(s,t=1){return ws(262,70,{tint:ts[s.tile],title:s.tileTitle},(e,n,i,r)=>{As(e,s.kicker,n,i+16),_o(e,t?"On the bill \u2713":"Logged",n+r,i+13,t?"done":"plain"),Vh(e,n-2,i+24,r+4,38),e.font=`600 13px ${Vf}`,is(e,lS(e,s.title,r-80),n+6,i+40,{size:13}),is(e,s.amount,n+r-6,i+40,{size:13,align:"right"}),Dt(e,s.sub,n+6,i+55,{size:10,color:qe.mute})})}var cS=[["Thu 17","Newbury 2:40","Copper Key","Declared"],["Sat 19","Kempton 3:15","Northern Lark","Declared"],["Tue 22","Lingfield 1:50","Silver Tide","Entered"]];function mg(){return ws(300,104,{tint:ts.racing,title:"Race plan",badge:"Racing yards"},(s,t,e,n)=>{As(s,"Next runners",t,e+16),Dt(s,"Entries close Mon 12:00",t+n,e+16,{size:9.5,weight:500,color:qe.mute,align:"right"}),Vh(s,t-2,e+24,n+4,72),cS.forEach(([i,r,o,a],l)=>{let c=e+24+l*24;l&&(s.fillStyle=qe.line,s.fillRect(t+4,c,n-8,.75));let h=c+15.5;Dt(s,i,t+6,h,{size:10.5,weight:600,color:Pt.teal}),Dt(s,r.split(" ")[0],t+44,h,{size:10.5,weight:500,color:qe.ink}),Dt(s,o,t+104,h,{size:10.5,weight:600,color:qe.ink}),_o(s,a,t+n-4,c+12,a==="Declared"?"done":"wait")})})}function Xf(s=0){return ws(262,70,{tint:ts.feed,title:"Feed and hay"},(t,e,n,i)=>{As(t,s?"Supplier bill \xB7 logged":"Supplier bill in",e,n+16),s&&_o(t,"Shared \u2713",e+i,n+13,"done"),Vh(t,e-2,n+24,i+4,38),is(t,"Feed merchant",e+6,n+40,{size:13}),is(t,"\xA3640.00",e+i-6,n+40,{size:13,align:"right"}),Dt(t,s?"Split across 17 horses":"Hay and haylage \xB7 December",e+6,n+55,{size:10,color:qe.mute})})}function gg(){return ws(272,74,{tint:ts.updates,title:"Owner updates"},(s,t,e,n)=>{As(s,"Weekly update \xB7 Northern Lark",t,e+16),is(s,"Worked well on the gallops",t,e+34,{size:12.5}),s.fillStyle="#ECE8DD",ce(s,t-2,e+43,n+4,23,11.5),s.fill(),s.fillStyle=Pt.teal,s.beginPath(),s.arc(t+9.5,e+54.5,8,0,7),s.fill(),Gf(s,"play",t+10.2,e+54.5,7,"#ffffff",Pt.teal),s.fillStyle=Pt.sageText;for(let i=0;i<26;i++){let r=2.5+8*Math.abs(Math.sin(i*1.7)*Math.cos(i*.6));s.fillRect(t+24+i*3.6,e+54.5-r/2,2,r)}Dt(s,"0:24",t+124,e+58,{size:9.5,weight:500,color:qe.mute}),_o(s,"Sent to 3 owners",t+n-3,e+54.5,"done")})}var xg=[{name:"M. Hartley",ini:"MH",pc:50,amt:"\xA3935.00",col:Pt.teal,fg:Pt.gold},{name:"J. Okafor",ini:"JO",pc:25,amt:"\xA3467.50",col:Pt.sageText,fg:"#ffffff"},{name:"Fenwick Syndicate",short:"Fenwick Synd.",ini:"FS",pc:25,amt:"\xA3467.50",col:Pt.gold,fg:Pt.teal}];function vg(){return ws(300,70,{tint:ts.owners,title:"Owners"},(s,t,e,n)=>{As(s,"Northern Lark \xB7 December",t,e+16),is(s,"Bill split 3 ways",t,e+34,{size:13}),is(s,"\xA31,870.00",t+n,e+34,{size:13,align:"right"});let i=t,r=n,o=e+43;xg.forEach((a,l)=>{let c=r*a.pc/100-(l<2?3:0);s.fillStyle=a.col,ce(s,i,o,c,8,4),s.fill(),Dt(s,`${a.name.startsWith("Fenwick")?"Fenwick":a.name.split(" ")[1]} ${a.pc}%`,i,o+21,{size:10,weight:600,color:qe.mute}),i+=c+3})})}function _g(s=0){return ws(276,108,{tint:ts.finances,title:"Invoices and Xero",brand:"equitab"},(t,e,n,i)=>{As(t,"Owner invoices \xB7 Northern Lark",e,n+16),Dt(t,`${s} of 3 paid`,e+i,n+16,{size:9.5,weight:600,color:s===3?Pt.pillFg:qe.mute,align:"right"}),Vh(t,e-2,n+24,i+4,78),xg.forEach((r,o)=>{let a=n+24+o*26;o&&(t.fillStyle=qe.line,t.fillRect(e+4,a,i-8,.75));let l=a+13;t.fillStyle=r.col,t.beginPath(),t.arc(e+14,l,8.5,0,7),t.fill(),Dt(t,r.ini,e+14,l+2.8,{size:7.5,weight:700,color:r.fg,align:"center"}),Dt(t,r.short??r.name,e+28,l+3.6,{size:10.5,weight:600,color:qe.ink}),Dt(t,r.amt,e+i-62,l+3.6,{size:10.5,weight:600,color:qe.ink,align:"right"}),_o(t,o<s?"Paid \u2713":"Sent",e+i-5,l,o<s?"done":"sent")})})}function yg(){return ws(262,52,{tint:ts.portal,title:"Payment portal",brand:"equitab"},(s,t,e,n)=>{s.fillStyle=Pt.pillBg,s.beginPath(),s.arc(t+13,e+27,13,0,7),s.fill(),Gf(s,"check",t+13,e+27,7,Pt.pillFg,Pt.pillBg),As(s,"Payment received",t+34,e+17),Dt(s,"now",t+n,e+17,{size:9.5,weight:500,color:qe.mute,align:"right"}),is(s,"\xA3935.00 \xB7 M. Hartley",t+34,e+33,{size:13}),Dt(s,"Paid in the owner portal",t+34,e+46,{size:10,color:qe.mute})})}function Mg(){return ws(250,52,{tint:ts.finances,title:"Invoices and Xero",brand:"equitab"},(s,t,e,n)=>{s.fillStyle=Pt.teal,s.beginPath(),s.arc(t+13,e+27,13,0,7),s.fill(),Gf(s,"sync",t+13,e+27,9,"#ffffff",Pt.teal),As(s,"Xero",t+34,e+17),_o(s,"Synced \u2713",t+n,e+14,"done"),is(s,"Books up to date",t+34,e+33,{size:13}),Dt(s,"3 payments matched",t+34,e+46,{size:10,color:qe.mute})})}function Yf(s,t,e,n=!0){let[,i]=Si(2,2);i.font=`600 15px ${Ae}`;let r=i.measureText(t).width;i.font=`500 12px ${ns}`;let o=i.measureText(e).width,a=Math.ceil(Math.max(r,o)+76),l=52;return pg(a,l,(c,h)=>{c.shadowColor=n?"rgba(30,74,76,0.30)":"rgba(10,30,31,0.30)",c.shadowBlur=18*h,c.shadowOffsetY=7*h,c.fillStyle=n?Pt.teal:Pt.ivory,ce(c,0,0,a,l,l/2),c.fill(),c.shadowColor="transparent",c.fillStyle=n?Pt.gold:Pt.teal,c.beginPath(),c.arc(26,26,14.5,0,7),c.fill(),Dt(c,String(s),26,31.2,{size:14,weight:700,color:n?Pt.teal:Pt.gold,align:"center",font:Ae}),Dt(c,t,51,23.5,{size:15,weight:600,color:n?"#ffffff":Pt.teal,font:Ae}),Dt(c,e,51,40,{size:12,weight:500,color:n?"rgba(255,255,255,0.74)":qe.mute})})}function bg(s={}){let t=new At;t.name="barn";let e=3.4,n=2.2,i=e/2+n,r=2.45,o=.3,a=r+i*o,l=a-e/2*o,c={x0:-8.5,z:-6},h={x:6,z1:4.5},u=ot("#f1ece1",{roughness:.9}),d=ot("#e2d8c4",{roughness:.95}),f=ot("#6f8487",{roughness:.8}),m=ot("#5f7477",{roughness:.8}),x=ot("#e6ddcb",{roughness:.85}),g=ot("#3d5c5d",{roughness:.8}),p=ot("#2f4a4b",{roughness:.8}),y=ot("#26302f",{roughness:.9}),_=ot("#3a4b52",{roughness:.4}),v=ot("#d8ccb4",{roughness:.9}),R=(Q,St,ft,G,Y,P,ht)=>{let tt=new Pe(Q,St,ft);return tt.translate(Y,P,ht),G.map&&Uf(tt,1),O(tt,G)};t.add(R(c.x0*-1+h.x-e/2+0,.08,i*2,d,(c.x0+h.x-e/2)/2,.04,c.z)),t.add(R(i*2,.08,h.z1-(c.z-i),d,h.x,.04,(h.z1+c.z-i)/2));let E={x0:c.x0,x1:h.x-e/2,z0:c.z-e/2,z1:c.z+e/2},A={x0:h.x-e/2,x1:h.x+e/2,z0:c.z-e/2,z1:h.z1};for(let Q of[E,A]){let St=Q.x1-Q.x0,ft=Q.z1-Q.z0;t.add(R(St,l,ft,u,(Q.x0+Q.x1)/2,l/2+.08,(Q.z0+Q.z1)/2)),t.add(R(St+.04,.35,ft+.04,v,(Q.x0+Q.x1)/2,.25,(Q.z0+Q.z1)/2))}let C=Q=>{let St=new Qe;St.moveTo(-Q/2,0),St.lineTo(Q/2,0),St.lineTo(0,Q/2*o),St.closePath();let ft=new yi(St,{depth:.12,bevelEnabled:!1});return ft.translate(0,0,-.06),Uf(ft,1),ft};{let Q=O(C(e),u);Q.rotation.y=Math.PI/2,Q.position.set(c.x0,l+.08,c.z),t.add(Q)}{let Q=O(C(e),u);Q.position.set(h.x,l+.08,h.z1),t.add(Q)}let S=Math.atan(o),M=i/Math.cos(S)+.12,D=(Q,St,ft,G)=>{let Y=new At;for(let ht of[1,-1]){let tt=new At,ut=O(new Pe(Q,.08,M),f);ut.position.set(0,0,M/2),tt.add(ut);let rt=O(new Pe(Q+.06,.16,.06),m);rt.position.set(0,-.04,M),tt.add(rt),tt.rotation.set(ht===1?S:-S,ht===1?0:Math.PI,0),Y.add(tt)}let P=O(new Ne(.09,.09,Q+.02,8,1,!1,0,Math.PI),m);return P.rotation.z=Math.PI/2,P.position.y=.04,Y.add(P),Y.position.set(ft,a+.08,G),St||(Y.rotation.y=Math.PI/2),Y},V=h.x+i-(c.x0-.5);t.add(D(V,!0,(c.x0-.5+h.x+i)/2,c.z));let F=h.z1+.5-(c.z-i);t.add(D(F,!1,h.x,(h.z1+.5+c.z-i)/2));{let Q=O(C(i*2),u);Q.rotation.y=Math.PI/2,Q.position.set(h.x+i-.04,r+.08,c.z),Q.scale.set(1,1,.6),t.add(Q)}{let Q=O(C(i*2),u);Q.position.set(h.x,r+.08,c.z-i+.04),Q.scale.set(1,1,.6),t.add(Q)}let K=(Q,St,ft,G,Y)=>{for(let tt=0;tt<=Y;tt++){let ut=tt/Y,rt=Q+(ft-Q)*ut,It=St+(G-St)*ut;t.add(R(.16,r,.16,x,rt,r/2+.08,It))}let P=Math.hypot(ft-Q,G-St),ht=R(Math.abs(ft-Q)>.01?P:.18,.22,Math.abs(G-St)>.01?P:.18,x,(Q+ft)/2,r-.03,(St+G)/2);t.add(ht)},$=c.z+i-.12,U=c.z-i+.12,B=h.x-i+.12,L=h.x+i-.12;K(c.x0-.3,$,B,$,4),K(c.x0-.3,U,L,U,5),K(B,$,B,h.z1+.3,3),K(L,U,L,h.z1+.3,5);let J=[],st=(Q,St,ft,G,Y)=>{let P=new At;P.add(z(O(new Pe(1.36,2.32,.06),p),0,1.24,0)),P.add(z(O(new Pe(1.2,1.12,.08),g),0,.68,.02));for(let ht of[1,-1])P.add(le(z(O(new Pe(1.45,.08,.04),p),0,.68,.07),0,0,ht*.75));if(G)P.add(z(O(new Pe(1.16,1,.07),y),0,1.82,.01));else{P.add(z(O(new Pe(1.2,1.04,.08),g),0,1.82,.02));for(let ht=-2;ht<=2;ht++)P.add(z(O(new Pe(.04,.95,.03),p),ht*.22,1.82,.07))}if(P.position.set(Q,.08,St),P.rotation.y=ft,t.add(P),G&&Y){let ht=Fh({...Y,headOnly:!0});Bh(ht,{neck:1.2,head:-.42,headY:Y.turn??0});let tt=new At;tt.add(ht),ht.position.set(0,-.12,-.62-.18),tt.position.set(Q,.08,St),tt.rotation.y=ft,t.add(tt),J.push(ht)}},j=4,dt=(E.x1-E.x0)/j,_t=[{coat:"bay",blaze:!0,turn:.35},null,{coat:"black",star:!0,turn:-.3},{coat:"grey",turn:.2}];for(let Q=0;Q<j;Q++)st(E.x0+dt*(Q+.5),E.z1+.03,0,_t[Q]!==null,_t[Q]);let q=E.z1,at=3,mt=(A.z1-q)/at,ct=[{coat:"chestnut",blaze:!0,turn:-.4},null,{coat:"palomino",turn:.2}];for(let Q=0;Q<at;Q++)st(A.x0-.03,q+mt*(Q+.5),-Math.PI/2,ct[Q]!==null,ct[Q]);{let Q=new At;Q.add(z(O(new Pe(1.1,2.2,.06),p),0,1.18,0)),Q.add(z(O(new Pe(.96,2.04,.08),ot("#6e4a30")),0,1.1,.02)),Q.position.set(A.x0-.03,.08,E.z0+.95),Q.rotation.y=-Math.PI/2,t.add(Q)}let yt=(Q,St,ft,G)=>{let Y=new At;Y.add(O(new Pe(.95,.8,.06),p)),Y.add(z(O(new Pe(.8,.66,.07),_),0,0,.01)),Y.add(z(O(new Pe(.05,.66,.08),p),0,0,.02)),Y.position.set(Q,St,ft),Y.rotation.y=G,t.add(Y)};for(let Q=0;Q<j;Q++)yt(E.x0+dt*(Q+.5),1.9,E.z0-.03,Math.PI);for(let Q=0;Q<4;Q++)yt(A.x1+.03,1.9,A.z0+(A.z1-A.z0)*(Q+.5)/4,Math.PI/2);yt(c.x0-.03,1.9,c.z,-Math.PI/2),yt(h.x,1.9,h.z1+.03,0);{let Q=new At;Q.add(O(new Pe(.85,.6,.32),ot("#eef0f0",{roughness:.4}))),Q.add(z(le(O(new Ne(.21,.21,.02,24),ot("#9aa2a6",{roughness:.5})),Math.PI/2,0,0),-.12,0,.165)),Q.position.set(c.x0-.18,.45,c.z+.9),Q.rotation.y=-Math.PI/2,t.add(Q)}return t.traverse(Q=>{Q.isMesh&&(Q.castShadow=!0,Q.receiveShadow=!0)}),t.userData={heads:J,A:c,B:h,HALF:i,D:e,blockA:E,blockB:A,eave:r,ridge:a},t}var Gh=["#7f9a87","#87a18f","#90a897"],rE=Pt.hedge;function Sg(s){let{world:t,add:e,person:n,horse:i,rope:r,updaters:o,glowM:a,slab:l,lawnM:c,gravelM:h,gallopM:u,rrShape:d,flat:f,SILK:m,BRAND:x}=s,g=l({type:"rrect",w:32,d:24,r:5,thick:1.4,topMaterial:c});t.add(g),g.add(f(d(27,16.5,2.5),h,-.5,.012,-3.5));let p=bg();e(g,p,2,0,-2),p.userData.heads.forEach(ft=>{ft.parent.userData.dynamic=!0}),p.userData.heads.forEach((ft,G)=>o.push(Y=>{ft.userData.J.head.rotation.y=Math.sin(Y*.5+G*1.7)*.35,ft.userData.J.neck.rotation.x=1.2+Math.sin(Y*.7+G)*.05}));let _=e(g,qm(4.2,{floor:"#ddd3c0",rail:"#4f6f70"}),-9,0,7).userData.spin;_.userData.dynamic=!0;let v=[["grey",m.sheet],["chestnut",null],["bay",m.sheet],["black",null]].map(([ft,G],Y)=>{let P=i({coat:ft,tb:!0,halter:"#2b2b2b",rug:G,rugTrim:m.trim,socks:Y===1?["hl"]:[]}),ht=Y/4*Math.PI*2+Math.PI/4;return P.position.set(Math.cos(ht)*3.55,0,Math.sin(ht)*3.55),P.rotation.y=Math.atan2(Math.sin(ht),-Math.cos(ht)),_.add(P),P});o.push(ft=>{_.rotation.y=ft*.38,v.forEach((G,Y)=>{zh(G,ft*.8+Y*.27,"walk"),G.userData.J.tail.rotation.z=.12*Math.sin(ft*1.1+Y)})});let R=e(g,Km(3.2,4.2),-11.6,0,-6.4),E=e(R,i({coat:"bay",tb:!0,halter:m.trim,blaze:!0,socks:["fl","hr"]},"rest"),0,.08,.1,Math.PI);E.userData.dynamic=!0;let A=e(R,n({shirt:"#2c4a7a",pants:"#2c4a7a",boots:"#1f2a36",hair:"#3a2a20",hairStyle:"bun",mouth:"line"},{...bi.offer,shR:[-1.2,0,-.25],elR:[-.55],shL:[-.5,0,.1],elL:[-.8],neck:[-.15]}),.9,.08,-.75,-Math.PI/2-.15);A.userData.dynamic=!0;{let ft=new At;ft.add(z(O(Gt(.5,.32,.28,.05,2),ot("#1f2a36",{roughness:.55})),0,.16,0)),ft.add(z(O(Gt(.14,.04,.02,.005,1),ot("#e8eef0")),0,.2,.145)),ft.add(z(O(Gt(.04,.14,.02,.005,1),ot("#e8eef0")),0,.2,.145)),o.push(G=>{E.userData.J.tail.rotation.z=.25*Math.sin(G*1.3),E.userData.J.head.rotation.y=.12*Math.sin(G*.5)})}let C=e(g,new At,-6.6,0,-1.6,-Math.PI/2+.3),S=e(C,i({coat:"chestnut",tb:!0,halter:m.trim,blaze:!0,socks:["hl"]},"shoe"),0,0,0);S.userData.dynamic=!0;let M=e(C,n({shirt:"#6a7c8c",apron:"#7a4b2c",pants:"#3a3a3a",hat:"cap",hatColor:"#2d3b4a",beard:!0,hair:"#5b4636"},"farrier"),.38,0,.98,Math.PI+.25);M.userData.dynamic=!0,o.push(ft=>{S.userData.J.tail.rotation.z=.3*Math.sin(ft*1.1+1),S.userData.J.head.rotation.y=.15*Math.sin(ft*.6)});let D=e(g,i({coat:"chestnut",tb:!0,halter:m.trim,star:!0,socks:["fl"],rug:m.sheet,rugTrim:m.trim}),0,0,0),V=e(g,n({shirt:"#f0efe9",jacket:m.top,pants:"#2f3b4a",boots:"#1f3a2f",hat:"beanie",hatColor:m.sheet,mouth:"line"},"lead"),0,0,0);D.userData.dynamic=!0,V.userData.dynamic=!0,r([V.userData.J.handR,D.userData.J.ring],.18,.016,m.trim),o.push(ft=>{let G=ft*.42,Y=0,P=.6,ht=3.6,tt=2,ut=Y+Math.cos(G)*ht,rt=P+Math.sin(G)*tt,It=-Math.sin(G)*ht,Et=Math.cos(G)*tt,I=Math.hypot(It,Et);It/=I,Et/=I,D.position.set(ut,0,rt),D.rotation.y=Math.atan2(It,Et),zh(D,ft*.85,"walk"),V.position.set(ut+It*.55+Et*.85,0,rt+Et*.55-It*.85),V.rotation.y=D.rotation.y;let T=Math.sin(ft*.85*Math.PI*2)*.38;po(gr(V,{...bi.lead,hipL:[-T-.05],kneeL:[Math.max(0,T)*.8+.1],hipR:[T-.05],kneeR:[Math.max(0,-T)*.8+.1]}),0)}),e(g,Jm(x.teal,x.lime),12.1,0,7.1,0),e(g,Ha(.95,Gh[0]),-14.2,0,-10.2),e(g,Ha(1.05,Gh[1]),14.1,0,-10.2),e(g,Ha(.8,Gh[2]),-14.5,0,1.1),e(g,Ha(.75,Gh[0]),14.3,0,.6);let F=l({type:"rrect",w:50,d:11,r:4.5,thick:1.2,topMaterial:c});F.position.set(0,-1.6,25.5),F.rotation.z=.035,t.add(F),F.add(f(d(39,3.8,1.9),u,0,.014,-1.2)),e(F,Of([[-16.5,-3.25],[16.5,-3.25]]),0,0,0),e(F,Of([[-16.5,.85],[16.5,.85]]),0,0,0);for(let ft of[-14,-7,0,7,14])e(F,Zm("#f7f7f2",x.teal),ft,0,-3.65);let K=e(F,n({shirt:"#e9e4d8",jacket:"#3c4a3e",pants:"#c9b79a",boots:"#4a3426",hat:"cap",hatColor:"#6b5a45",mouth:"line"},"binoculars"),4.6,0,-4.45,-.55),$=e(F,n({shirt:"#ececec",jacket:"#22304a",pants:"#2b2f38",boots:"#2a211b",hair:"#9a948c",mouth:"smile"},{...bi.point,shR:[-1.45,0,-.55],neck:[0,-.45,0]}),5.6,0,-4.7,-.35);K.userData.dynamic=!0,$.userData.dynamic=!0,o.push(ft=>{K.rotation.y=-.55+.25*Math.sin(ft*.21)});let U={x0:-16.5,x1:16.5,zg:-1.2,zr:2.9};U.zc=(U.zg+U.zr)/2,U.R=(U.zr-U.zg)/2;let B=6.5,L=3.4,J=10.5,st=3.4,j=B+L+J+st,dt=2,_t=1,q=1.55,at=ft=>{ft=(ft%j+j)%j;let G,Y,P,ht,tt,ut;if(ft<B){let rt=ft/B,It=rt*rt*(3-2*rt);G=U.x0+(U.x1-U.x0)*It,Y=U.zg,P=1,ht=0,tt=rt<.14||rt>.88?"canter":"gallop",ut=dt*ft}else if((ft-=B)<L){let rt=-Math.PI/2+Math.PI*ft/L;G=U.x1+U.R*Math.cos(rt),Y=U.zc+U.R*Math.sin(rt),P=-Math.sin(rt),ht=Math.cos(rt),tt="walk",ut=dt*B+_t*ft}else if((ft-=L)<J){let rt=ft/J;G=U.x1+(U.x0-U.x1)*rt,Y=U.zr,P=-1,ht=0,tt="trot",ut=dt*B+_t*L+q*ft}else{ft-=J;let rt=Math.PI/2+Math.PI*ft/st;G=U.x0+U.R*Math.cos(rt),Y=U.zc+U.R*Math.sin(rt),P=-Math.sin(rt),ht=Math.cos(rt),tt="walk",ut=dt*B+_t*L+q*J+_t*ft}return{x:G,z:Y,dx:P,dz:ht,seg:tt,ph:ut}},mt=[];[["bay",["hl"]],["grey",[]],["black",["fl"]],["chestnut",["hl","hr"]],["bay",[]],["grey",["fr"]]].forEach(([ft,G],Y)=>{let P=Math.floor(Y/2),ht=Y%2?1:-1,tt=i({coat:ft,socks:G,tb:!0,saddle:!0,shortIrons:!0,pad:m.pad,padTrim:m.trim,leather:"#2a1d16",sheet:m.sheet,sheetTrim:m.trim,halter:"#2a1d16",blaze:Y===3,star:Y===0});e(F,tt,0,0,0);let ut=n({shirt:m.top,vest:m.vest,vestStripe:!1,pants:"#efe9dc",tallBoots:!0,boots:"#161616",gloves:"#161616",hat:"helmet",hatColor:m.cap,mouth:"line",hairStyle:Y%3===1?"bun":"short",hair:["#3a2a20","#8a5a32","#1d1511"][Y%3]},"jockey");tt.userData.J.body.add(ut),r([ut.userData.J.handL,tt.userData.J.ring,ut.userData.J.handR],[.03,.03],.011,"#2a1d16"),tt.userData.dynamic=!0,mt.push({h:tt,rider:ut,off:-P*(j/3)-(ht>0?.35:0),lat:ht*.68,cyc:Y*.13})}),o.push(ft=>{for(let G of mt){let Y=at(ft+G.off),P=Y.x+Y.dz*G.lat,ht=Y.z-Y.dx*G.lat;G.h.position.set(P,0,ht),G.h.rotation.y=Math.atan2(Y.dx,Y.dz),zh(G.h,Y.ph+G.cyc,Y.seg),Y.seg!=="gallop"&&(G.h.userData.J.head.rotation.x=.36);let tt=Y.seg==="gallop"||Y.seg==="canter";G.fast!==tt&&(G.fast=tt,gr(G.rider,bi[tt?"jockey":"jockeyWalk"]),tt?G.rider.position.set(0,.98,.16):G.rider.position.set(0,.82,.06))}}),F.updateMatrixWorld(!0);let yt=F.localToWorld(new w(3,0,-5.3));{let ft=new w(3,-.02,11.6),G=yt.clone().setY(yt.y-.02),Y=G.clone().sub(ft),P=Y.length(),ht=new At;ht.position.copy(ft).add(G).multiplyScalar(.5),ht.rotation.order="YXZ",ht.rotation.y=Math.atan2(Y.x,Y.z),ht.rotation.x=-Math.asin(Y.y/P),ht.add(z(O(Gt(2.3,.22,P,.06,1),ot("#c4c9c2",{roughness:.9})),0,-.11,0)),ht.add(z(O(Gt(2,.5,P-.6,.2,2),ot("#4d5a54",{roughness:.8})),0,-.45,0));let tt=a();for(let ut of[1,-1]){let rt=O(ee(.035,.035,P,6),tt,{cast:!1,receive:!1});rt.rotation.x=Math.PI/2,rt.position.set(1.16*ut,0,0),rt.userData.noAO=!0,ht.add(rt)}t.add(ht)}let Q=(ft,G,Y)=>F.localToWorld(new w(ft,G,Y));g.updateMatrixWorld(!0);let St={vet:new w(-11.6+.2,1.9,-6.4-.6),farrier:C.localToWorld(new w(0,1.75,.2)),box:new w(12.1,3.3,7.1),entry:Q(9,1.6,-1.2),tag:Q(-12,-.55,5.4)};return{yard:g,gal:F,galTop:Q,anchors:St}}function Eg(s,t){let{world:e,add:n,person:i,updaters:r,slab:o}=s,a=20,l=14,c=Vm();c.repeat.set(1/4,1/4);let h=new we({map:c,roughness:.7}),u=o({type:"rrect",w:a,d:l,r:3,thick:1.1,topMaterial:h});u.position.set(...t),e.add(u);let d=ot("#f6f6f3",{roughness:.85}),f=ot("#1E4A4C",{roughness:.6}),m=2.5,x=.2,g=-l/2+.75,p=a/2-.75,y=2.25,_=[[-6.6,g],[a/2-3,g]];for(let j=1;j<=8;j++){let dt=-Math.PI/2+j/8*(Math.PI/2);_.push([a/2-3+Math.cos(dt)*y,-l/2+3+Math.sin(dt)*y])}_.push([p,3.6]);for(let j=0;j<_.length-1;j++){let[dt,_t]=_[j],[q,at]=_[j+1],mt=Math.hypot(q-dt,at-_t)+.02,ct=Math.atan2(q-dt,at-_t),yt=new At;yt.position.set((dt+q)/2,0,(_t+at)/2),yt.rotation.y=ct,yt.add(z(O(Gt(x,m,mt,.02,1),d),0,m/2,0)),yt.add(z(O(Gt(x+.02,.06,mt,.01,1),f),0,m+.03,0)),u.add(yt)}let v=$m(ug(),3);v.position.set(2.4,1.55,g+x/2+.04),u.add(v),u.add(z(O(Gt(.55,.85,3.2,.04,1),ot("#eeeeea",{roughness:.6})),p-.4,.425,.2)),n(u,Bf(1.15),a/2-2,0,-l/2+1.9),n(u,Bf(1),-a/2+1.6,0,l/2-1.6);{u.add(z(O(new Ne(2.1,2.1,.012,48),ot("#e5ebe8",{roughness:.95}),{cast:!1}),5.4,.006,4.2)),u.add(z(O(new Ne(.62,.62,.045,32),ot("#f7f7f4",{roughness:.5})),5.4,.74,4.2)),u.add(z(O(new Ne(.05,.05,.72,10),ot("#1E4A4C")),5.4,.37,4.2)),u.add(z(O(new Ne(.32,.32,.03,24),ot("#1E4A4C")),5.4,.015,4.2));for(let _t of[.6,2.4,4.3])n(u,Ff("#4F7270"),5.4+Math.sin(_t)*1,0,4.2+Math.cos(_t)*1,_t+Math.PI)}let R=2.4,E=.9;n(u,jm(6.2,1.6),R,0,E);let C=[{x:-1.6,side:1,o:{shirt:"#f2f2ee",jacket:"#28595A",pants:"#2f3b4a",hair:"#3a2a20",hairStyle:"pony",mouth:"line"}},{x:.4,side:1,o:{shirt:"#dfe9f2",pants:"#2b2f38",hair:"#1d1511",mouth:"line"}},{x:2.4,side:1,o:{shirt:"#f4efe4",vest:"#1E4A4C",vestStripe:!1,pants:"#3d4f6e",hair:"#8a5a32",hairStyle:"bun",mouth:"line"}},{x:-.6,side:-1,o:{shirt:"#ffffff",jacket:"#2c4a63",pants:"#2b2f38",hair:"#6b4a2e",hairStyle:"long",mouth:"smile",skin:"#c68c6a"}},{x:1.4,side:-1,o:{shirt:"#eef0ec",pants:"#3a3f47",hair:"#2a1d16",mouth:"smile",skin:"#8d5a3b",beard:!0}}].map((j,dt)=>{let _t=E+j.side*1.08,q=j.side>0?Math.PI:0;n(u,Ff(dt%2?"#28595A":"#1E4A4C"),R+j.x,0,_t+j.side*.04,q);let at=i(j.o,"type");at.position.set(R+j.x,0,_t),at.rotation.y=q,u.add(at),at.userData.dynamic=!0;let mt=kh(og(dt),{body:dt===3?"#9aa3a8":"#cfd3d6"});return n(u,mt,R+j.x,.75,E+j.side*.33,q),{p:at,i:dt}});r.push(j=>{for(let{p:dt,i:_t}of C){let q=dt.userData.J;q.elL.rotation.x=-1.02+.07*Math.sin(j*13+_t*1.7),q.elR.rotation.x=-1.02+.07*Math.sin(j*13+_t*1.7+2.1),q.head.rotation.y=.18*Math.sin(j*.37+_t*2.3)*(Math.sin(j*.11+_t)>.6?1:.15)}});let S=-.35,M=-5.6,D=-3.6;n(u,Qm(hg()),M,0,D,S);let V=[Math.sin(S),Math.cos(S)],F=[Math.cos(S),-Math.sin(S)],K=[M+V[0]*1.45,D+V[1]*1.45],$=i({shirt:"#e9e4d8",jacket:"#3c4a3e",pants:"#c9b79a",boots:"#4a3426",hat:"cap",hatColor:"#6b5a45",mouth:"line"},"stand");u.add($),$.userData.dynamic=!0;let U=Math.atan2(-V[0],-V[1]),B=(j,dt)=>Math.atan2(R-j,E-dt),L=2,J=j=>j*j*(3-2*j),st=(j,dt,_t)=>{let q=dt-j;for(;q>Math.PI;)q-=Math.PI*2;for(;q<-Math.PI;)q+=Math.PI*2;return j+q*_t};return r.push(j=>{let _t=(j%15+15)%15,q,at,mt,ct=!1,yt=Math.atan2(F[0],F[1]),Q=Math.atan2(-F[0],-F[1]);if(_t<4){let G=_t/4;q=-L+2*L*J(G),at=yt,ct=!0}else if(_t<7.5)q=L,at=st(yt,U,Math.min(1,(_t-4)/.5)),mt={...bi.point,shR:[-1.5,0,-.2],neck:[0,.25,0]};else if(_t<11.5){let G=(_t-7.5)/4;q=L-2*L*J(G),at=st(U,Q,Math.min(1,(_t-7.5)/.4)),ct=!0}else{q=-L;let G=K[0]-F[0]*L,Y=K[1]-F[1]*L;at=st(Q,B(G,Y),Math.min(1,(_t-11.5)/.5)),mt={...bi.offer,shR:[-1,0,-.35],elR:[-.6]}}let St=K[0]+F[0]*q,ft=K[1]+F[1]*q;$.position.set(St,0,ft),$.rotation.y=at,gr($,ct?Nf(j*1.1):{...Nf(0),hipL:[0],kneeL:[.05],hipR:[0],kneeR:[.05],shL:[0,0,.08],shR:[0,0,-.08],...mt}),po($,0)}),{isl:u,size:{w:a,d:l},people:C.length+1,top:(j,dt,_t)=>u.localToWorld(new w(j,dt,_t))}}function Tg(s,t){let{world:e,add:n,person:i,updaters:r,slab:o}=s,a=24,l=18,c=Gm();c.repeat.set(1/4,1/4);let h=new we({map:c,roughness:.6}),u=o({type:"rrect",w:a,d:l,r:3.5,thick:1.1,topMaterial:h});u.position.set(...t),e.add(u);let d=-.5,f=kh(rg(),{open:.2});f.scale.setScalar(23),n(u,f,-1.7,0,-4.4,d);let m=z(O(Gt(9,.06,6.4,.5,2),ot("#e5ebe8",{roughness:.7}),{cast:!1}),-1.7,.03,-4.4);m.rotation.y=d,u.add(m);let x=zf(lg(),3.2,3.2,{depth:.26,radius:.45}),g=new At;g.position.set(-8.7,1.75,-1.2),g.rotation.y=d+.15,u.add(g),g.add(x),u.add(z(O(ee(.9,1,.16,32),ot("#ffffff",{roughness:.4})),-8.7,.08,-1.2)),u.add(z(O(ee(.05,.05,.3,8),ot("#cfd6d2")),-8.7,.3,-1.2)),g.userData.dynamic=!0,r.push($=>{g.position.y=2.1+.08*Math.sin($*1.1)});let p=["Jul","Aug","Sep","Oct","Nov","Dec"],y=[31,34,36,39,43,48.3],_=new At;_.position.set(-1.4,0,4.6),_.rotation.y=d,_.scale.setScalar(1.2),u.add(_),_.add(z(O(Gt(6.4,.22,1.9,.08,2),ot("#ffffff",{roughness:.5})),0,.11,0));let v=new zt(new Xe(6.2,.2*6.2/8),new de({map:dg(p),toneMapped:!1}));v.position.set(0,.06+.1,.955),v.scale.y=.9,v.userData.noAO=!0,_.add(v);let R=y.map(($,U)=>{let B=$/50*3.4,L=O(Gt(.62,1,.62,.06,2),ot(U===5?"#1E4A4C":"#BFCEC6",{roughness:.45}));return L.geometry.translate(0,.5,0),L.position.set(-2.6+U*1.04,.22,0),L.scale.y=B,_.add(L),L.userData.h=B,L.userData.dynamic=!0,L}),E=y.map(($,U)=>new w(-2.6+U*1.04,.22+$/50*3.4+.45,0)),A=new de({color:"#1E4A4C",toneMapped:!1}),C=new zt(new Ln(new ri(E),60,.045,6),A);C.userData.noAO=!0,_.add(C),E.forEach($=>{let U=O(new Be(.1,12,8),A,{cast:!1});U.position.copy($),_.add(U)}),C.userData.dynamic=!0;let S=zf(fg("\xA348,260","Invoiced in December"),3,1.125,{depth:.08,radius:.22});S.position.set(-2.3,4.2,.3),_.add(S),r.push($=>{let U=($%14+14)%14;R.forEach((L,J)=>{let st=Math.min(1,Math.max(0,(U-J*.12)/.9)),j=1-Math.pow(1-st,3);L.scale.y=Math.max(.001,L.userData.h*(.25+.75*j))});let B=Math.min(1,Math.max(0,(U-1)/.6));C.visible=B>.5});let M=tg(cg(),1.6),D=new At;D.position.set(5.6,.18,5.6),D.rotation.y=d-.1,u.add(D),u.add(z(O(ee(1.15,1.25,.18,32),ot("#ffffff",{roughness:.4})),5.6,.09,5.6)),D.add(M),M.rotation.x=-.1;let V={k:0};r.push(()=>{M.userData.screen.material.color.setScalar(1+.3*V.k)});let F=[{pos:[6.4,-6.6],o:{shirt:"#ececec",jacket:"#22304a",pants:"#2b2f38",boots:"#2a211b",hair:"#9a948c",mouth:"smile"}},{pos:[8.9,-5],o:{shirt:"#f3efe6",jacket:"#b98a55",pants:"#2b2f38",boots:"#2a211b",hair:"#1d1511",hairStyle:"long",skin:"#8d5a3b",mouth:"smile"}},{pos:[10.7,-2.9],o:{shirt:"#e8eef0",jacket:"#3f5a3a",pants:"#5a5246",boots:"#3a2a20",hat:"cap",hatColor:"#6b5a45",hair:"#6b4a2e",mouth:"line"}}];return F.forEach(({pos:[$,U],o:B},L)=>{let J=i(B,"phone");n(u,J,$,0,U,d-.35-L*.12),J.userData.J.handR.add(z(O(Gt(.075,.15,.012,.01,1),ot("#0f1513",{roughness:.3})),0,-.05,.05))}),{isl:u,size:{w:a,d:l},top:($,U,B)=>u.localToWorld(new w($,U,B)),tile:g,laptop:f,flash:V,owners:F.map($=>$.pos)}}function wg(s,t){let{world:e,add:n,person:i,slab:r,gravelM:o}=s,l=r({type:"circle",r:4.6,thick:.9,topMaterial:o});l.position.set(...t),e.add(l);let c=new At,h=ot("#f4f4f1",{roughness:.5}),u=ot("#1d2a30",{roughness:.15,metalness:.3}),d=ot("#1b1b1b",{roughness:.6});c.add(z(O(Gt(1.7,1.55,2.6,.12,2),h),0,1.07,-.45)),c.add(z(O(Gt(1.66,1.05,1.1,.18,2),h),0,.82,1.35)),c.add(z(O(Gt(1.5,.42,.05,.04,1),u),0,1.05,1.9)),c.add(z(O(Gt(1.72,.14,2.6,.03,1),ot("#e0a33a",{roughness:.5})),0,.72,-.45));for(let[g,p]of[[-.8,-1.25],[.8,-1.25],[-.8,1.2],[.8,1.2]]){let y=O(ee(.3,.3,.24,16),d);y.rotation.z=Math.PI/2,y.position.set(g,.3,p),c.add(y)}n(l,c,-1.3,0,-.2,.9);let f=new At;f.add(z(O(Gt(1.3,.14,1.1,.02,1),ot("#c9a777",{roughness:.9})),0,.07,0));let m=ot("#efe6d2",{roughness:.9});for(let[g,p,y]of[[-.3,-.25,.27],[.3,-.25,.27],[-.3,.25,.27],[.3,.25,.27],[0,0,.53]])f.add(z(O(Gt(.55,.26,.45,.1,2),m),g,y,p));n(l,f,1.7,0,.6,.3);let x=i({shirt:"#f3efe6",jacket:"#e0a33a",pants:"#2f3b4a",boots:"#2a211b",hat:"beanie",hatColor:"#2f3b4a",mouth:"line"},"offer");return n(l,x,.6,0,1.9,-.9),x.userData.J.handR.add(z(O(Gt(.16,.22,.01,.005,1),ot("#ffffff")),0,-.1,.06)),{isl:l,top:(g,p,y)=>l.localToWorld(new w(g,p,y))}}var yo=null;function hS(){if(yo)return yo;let s=document.createElement("canvas");s.width=64,s.height=4;let t=s.getContext("2d");return t.fillStyle="#000",t.fillRect(0,0,64,4),t.fillStyle="#fff",t.fillRect(0,0,38,4),yo=new jn(s),yo.wrapS=yo.wrapT=Sn,yo}function vr(s,t,e,{lift:n=6,packets:i=3,speed:r=5,kind:o="dot",color:a,packetColor:l,cardTex:c=null,startPort:h=!0,endPort:u=!0}={}){let{world:d,updaters:f,theme:m}=s,x=new At;d.add(x);let g=t.clone().add(e).multiplyScalar(.5);g.y=Math.max(t.y,e.y)+n;let p=new oi(t.clone(),g,e.clone()),y=p.getLength(),_=hS().clone();_.needsUpdate=!0,_.repeat.set(y/1.1,1);let v=new de({color:a??m.flow,alphaMap:_,transparent:!0,opacity:.95,depthWrite:!1,toneMapped:!1});v.userData.flow=1;let R=new zt(new Ln(p,96,.07,6,!1),v);R.userData.noAO=!0,x.add(R);let E=new de({color:a??m.flow,transparent:!0,opacity:.18,depthWrite:!1,toneMapped:!1});E.userData.flow=1;let A=new zt(new Ln(p,96,.05,6,!1),E);A.userData.noAO=!0,x.add(A);let C=new de({color:a??m.flow,toneMapped:!1,transparent:!0,opacity:.9,depthWrite:!1});C.userData.flow=1;let S=new de({color:a??m.flow,toneMapped:!1,transparent:!0,opacity:.6,depthWrite:!1});S.userData.flow=1;let M=U=>{let B=new At;B.position.copy(U).setY(U.y+.03);let L=new zt(new qi(.55,.72,40),C);L.rotation.x=-Math.PI/2,B.add(L);let J=new zt(new _s(.28,24),C);return J.rotation.x=-Math.PI/2,B.add(J),B.traverse(st=>{st.userData.noAO=!0}),x.add(B),B};h&&M(t);let D=u?M(e):new At;u||(D.position.copy(e),x.add(D));let V=new zt(new qi(.75,.9,40),S);V.rotation.x=-Math.PI/2,V.userData.noAO=!0,V.visible=u,D.add(V);let F=[];for(let U=0;U<i;U++){let B;if(o==="card"){if(B=new At,B.add(O(Gt(.9,1.2,.05,.04,1),ot("#ffffff",{roughness:.5}))),c){let L=new zt(new Xe(.86,1.16),new de({map:c,toneMapped:!1}));L.position.z=.03,B.add(L);let J=L.clone();J.rotation.y=Math.PI,J.position.z=-.03,B.add(J)}}else{let L=new de({color:new Mt(l??m.packet),toneMapped:!1});L.userData.packet=1,B=new zt(new Be(.26,16,12),L);let J=new zt(new Be(.42,16,12),new de({color:L.color,transparent:!0,opacity:.25,depthWrite:!1,toneMapped:!1}));J.material.userData.packet=1,B.add(J)}B.traverse(L=>{L.userData.noAO=!0,L.castShadow=!1}),x.add(B),F.push(B)}let K=new w,$=new w;return f.push(U=>{_.offset.x=-U*r/1.1;let B=y/r/i;for(let J=0;J<i;J++){let st=((U/B+J)/i%1+1)%1,j=F[J];p.getPointAt(st,K),j.position.copy(K);let dt=Math.min(1,st/.06,(1-st)/.06);j.scale.setScalar(Math.max(.001,dt)),o==="card"&&(p.getTangentAt(st,$),j.rotation.set(0,Math.atan2($.x,$.z)+Math.PI/2,0),j.rotation.z=Math.sin(U*2+J)*.1)}let L=(U/B%1+1)%1;V.scale.setScalar(1+L*1.6),S.opacity=.6*(1-L)}),{curve:p,group:x,mid:p.getPoint(.5)}}var Ei=1920,Gn=32,qf={};function Wh(s,t,e,n){if(qf[s])return qf[s];let i=document.createElement("canvas");return i.width=t,i.height=e,n(i.getContext("2d"),t,e),qf[s]=new jn(i)}var uS=()=>Wh("line",4,16,s=>{let t=s.createLinearGradient(0,0,0,16);t.addColorStop(0,"rgba(255,255,255,0)"),t.addColorStop(.35,"#fff"),t.addColorStop(.65,"#fff"),t.addColorStop(1,"rgba(255,255,255,0)"),s.fillStyle=t,s.fillRect(0,0,4,16)}),Ag=()=>Wh("dot",64,64,s=>{s.fillStyle="rgba(255,255,255,0.3)",s.beginPath(),s.arc(32,32,31,0,7),s.fill(),s.fillStyle="#fff",s.beginPath(),s.arc(32,32,16,0,7),s.fill()}),dS=()=>Wh("ring",128,128,s=>{s.strokeStyle="#fff",s.lineWidth=5,s.beginPath(),s.arc(64,64,58,0,7),s.stroke()}),Rg=()=>Wh("glow",64,64,s=>{let t=s.createRadialGradient(32,32,0,32,32,32);t.addColorStop(0,"#fff"),t.addColorStop(.35,"#fff"),t.addColorStop(.5,"rgba(255,255,255,0.35)"),t.addColorStop(1,"rgba(255,255,255,0)"),s.fillStyle=t,s.fillRect(0,0,64,64)}),rs=s=>Math.min(1,Math.max(0,s)),Mo=s=>s*s*(3-2*s),fS=s=>1+(1.4+1)*Math.pow(s-1,3)+1.4*Math.pow(s-1,2),pS=.5,Cg=.45;function Pg(s,{accent:t="#28595A",dark:e=!0}={}){let n=new vi,i={VW:Ei,VH:Ei*9/16,ox:0,oy:0,W:Ei,H:Ei*9/16,band:!1},r=1,o=1,a=[0,0,Ei,Ei*9/16],l=new xi(0,Ei,0,-Ei*9/16,-10,10),c=new Mt,h=U=>c.setHex(parseInt(U.slice(1),16),Qi);h(t);let u=10,d=(U,B,L,J)=>{let st=new zt(new Xe(1,1),new de({map:U,transparent:!0,depthTest:!1,depthWrite:!1,toneMapped:!1}));return J&&(st.material.color=J),st.scale.set(B,L,1),st.renderOrder=u++,st.frustumCulled=!1,st.visible=!1,n.add(st),st},f=[],m=[],x=new w,g=(U,B=[0,0])=>(x.copy(U).project(s),B[0]=(i.ox+(x.x+1)/2*i.W)*r,B[1]=(i.oy+(1-x.y)/2*i.H)*r,B),p=U=>{let B={stem:!0,swap:[],...U};return B.stem&&(B.ping=d(dS(),1,1,c),B.line=d(uS(),1,2.4,c),B.dot=d(Ag(),13,13,c)),B.meshes=B.cards.map(L=>d(L.tex,L.w+es*2,L.h+es*2)),f.push(B),B},y=(U,B,L)=>{let J={curve:U,t:[B,L],trail:[.45,.28,.14].map(st=>({m:d(Rg(),1,1,c),o:st})),halo:d(Rg(),1,1,c),m:d(Ag(),1,1,c)};return m.push(J),J},_=64,v=(U,B)=>{let L=i.band&&U.band;if(!L)return null;let J=U.cards[0].w/2*o,st=Math.max(...U.cards.map(_t=>_t.h))/2*o,{x:j,y:dt}=L;if(j==="left"){if(j=a[0]+_+J,j+J>(L.edge??256))return null}else if(j==="right"&&(j=a[2]-_-J,j-J<(L.edge??1760)))return null;return dt==="top"?dt=a[1]+12*o+st:dt==="bottom"&&(dt=a[3]-12*o-st),[j-B[0],dt-B[1]]},R=1,E=U=>a[0]+Math.round((U-a[0])*R)/R,A=U=>a[1]+Math.round((U-a[1])*R)/R,C=[0,0],S=[0,0],M=U=>{let B=(U%Gn+Gn)%Gn;for(let L of f){let[J,st]=L.t;if(L.meshes.forEach(It=>{It.visible=!1}),L.line&&(L.line.visible=L.dot.visible=L.ping.visible=!1),B<J||B>st+Cg)continue;let j=rs((B-J)/pS),dt=rs((B-st)/Cg);g(L.anchor,C);let _t,q,at,mt=L.travel,ct=v(L,C)??L.off,yt=!mt||B>=mt.t1,Q=mt?mt.t1:J;if(yt)_t=C[0]+ct[0],q=C[1]+ct[1],at=mt?1:rs((j-.2)/.8);else{let It=Mo(rs((B-mt.t0)/(mt.t1-mt.t0)));g(mt.curve.getPointAt(It),S),_t=S[0]+mt.off0[0]+(ct[0]-mt.off0[0])*It,q=S[1]+mt.off0[1]+(ct[1]-mt.off0[1])*It,at=j}let St=yt?Mo(rs((B-Q)/.4)):0,ft=0;for(let[It,Et]of L.swap)B>=It&&(ft=Et);let G=L.meshes[ft],Y=L.cards[ft],P=o*(.86+.14*fS(at))*(1-.04*dt),ht=at*(1-dt),tt=10*o,ut=Y.w/2*P,rt=Y.h/2*P;if(_t=a[2]-a[0]>2*(ut+tt)?Math.min(Math.max(_t,a[0]+ut+tt),a[2]-ut-tt):(a[0]+a[2])/2,q=a[3]-a[1]>2*(rt+tt)?Math.min(Math.max(q,a[1]+rt+tt),a[3]-rt-tt):(a[1]+a[3])/2,yt&&at>=1&&dt===0&&(_t=E(_t-Y.pw*P/2)+Y.pw*P/2,q=A(q-Y.ph*P/2)+Y.ph*P/2),G.visible=ht>.003,G.material.opacity=ht,G.scale.set(Y.pw*P,Y.ph*P,1),G.position.set(_t,-(q-10*Mo(dt)),0),L.line&&St>0){let It=C[0]-_t,Et=C[1]-q,I=Y.w/2*P,T=Y.h/2*P,Z=Math.min(It?I/Math.abs(It):1e9,Et?T/Math.abs(Et):1e9),et=1-dt;if(Z<1){let Nt=_t+It*Z,Rt=q+Et*Z,Lt=C[0]+(Nt-C[0])*St,Kt=C[1]+(Rt-C[1])*St,vt=Math.hypot(Lt-C[0],Kt-C[1]);L.line.visible=vt>.5,L.line.position.set((C[0]+Lt)/2,-(C[1]+Kt)/2,0),L.line.rotation.z=Math.atan2(-(Kt-C[1]),Lt-C[0]),L.line.scale.set(vt,2.4*Math.max(1,o*.9),1),L.line.material.opacity=.7*et}L.dot.visible=!0;let pt=1+.5*Math.sin(Math.PI*rs(St*1.4));L.dot.scale.set(13*o*pt,13*o*pt,1),L.dot.position.set(C[0],-C[1],0),L.dot.material.opacity=et;let lt=rs((B-Q)/.9);if(lt<1){L.ping.visible=!0;let Nt=(14+46*Mo(lt))*o;L.ping.scale.set(Nt,Nt*.45,1),L.ping.position.set(C[0],-C[1],0),L.ping.material.opacity=.65*(1-lt)*et}}L.onUpdate?.(B,ht)}for(let L of m){let[J,st]=L.t;if([L.m,L.halo,...L.trail.map(mt=>mt.m)].forEach(mt=>{mt.visible=!1}),B<J||B>st)continue;let dt=(B-J)/(st-J),_t=Mo(dt),q=Math.min(1,dt/.12,(1-dt)/.12),at=(mt,ct,yt,Q)=>{g(L.curve.getPointAt(rs(ct)),S),mt.visible=Q>.01,mt.position.set(S[0],-S[1],0),mt.scale.set(yt,yt,1),mt.material.opacity=Q};at(L.halo,_t,44*o,q*.35),at(L.m,_t,19*o,q),L.trail.forEach((mt,ct)=>at(mt.m,_t-.03*(ct+1),(15-ct*3)*o,q*mt.o))}},D=[],V=(U,B,L,J,st,j=[0,0],dt=null)=>{let _t={dark:Yf(B,L,J,!0),light:Yf(B,L,J,!1)},q=d((e?_t.dark:_t.light).tex,1,1);q.renderOrder=1+D.length;let at={id:U,title:L,anchor:st,off:j,offBand:dt,vers:_t,m:q,box:null};return D.push(at),at},F=[],K=(U,B)=>{if(!F.length)return 1;let L=F.length-1;for(let j=0;j<F.length;j++)B>=F[j][1]&&(L=j);let J=F[(L+F.length-1)%F.length],st=Mo(rs((B-F[L][1]+Gn)%Gn/.6));return(F[L][0]===U?st:0)+(J[0]===U?1-st:0)},$=U=>{for(let B of D){let L=e?B.vers.dark:B.vers.light;B.m.material.map!==L.tex&&(B.m.material.map=L.tex),g(B.anchor,C);let J=i.band&&B.offBand||B.off,st=Math.min(o,1.25),j=L.w/2*st,dt=L.h/2*st,_t=8*st,q=L.pw*st,at=L.ph*st,mt=E(Math.min(Math.max(C[0]+J[0],a[0]+j+_t),a[2]-j-_t)-q/2)+q/2,ct=A(Math.min(Math.max(C[1]+J[1],a[1]+dt+_t),a[3]-dt-_t)-at/2)+at/2;B.m.visible=!0,B.m.material.opacity=.42+.58*K(B.id,U),B.m.scale.set(L.pw*st,L.ph*st,1),B.m.position.set(mt,-ct,0),B.box=[mt-j,ct-dt,mt+j,ct+dt]}};return{scene:n,camera:l,items:f,packets:m,tags:D,add:p,addPacket:y,addTag:V,update(U){M(U),$((U%Gn+Gn)%Gn)},setSections(U){F=U},setFrame(U,B=1){i={band:!1,...U},r=Ei/i.VW,o=U.cs??1,a[0]=i.ox*r,a[1]=i.oy*r,a[2]=(i.ox+i.W)*r,a[3]=(i.oy+i.H)*r,l.left=a[0],l.right=a[2],l.top=-a[1],l.bottom=-a[3],l.updateProjectionMatrix(),R=i.VW*B/Ei;for(let L of f)for(let J of L.cards)J.setScale?.(R*o);for(let L of D)L.vers.dark.setScale?.(R*Math.min(o,1.25)),L.vers.light.setScale?.(R*Math.min(o,1.25))},setSize(U,B,L=1){this.setFrame({VW:U,VH:B,ox:0,oy:0,W:U,H:B},L)},get cardScale(){return o},refOf(U){return g(U,[0,0])},get visible(){return a.slice()},setTheme({flow:U},B){h(U),e=B},hit(U,B){let L=(i.ox+U)*r,J=(i.oy+B)*r;for(let st of D){let j=st.box;if(j&&L>=j[0]&&L<=j[2]&&J>=j[1]&&J<=j[3])return st}return null}}}function Ig(s,t){let e=o=>o.clone(),n=(o,a,l=7)=>{let c=o.clone().add(a).multiplyScalar(.5);return c.y=Math.max(o.y,a.y)+l,new oi(o.clone(),c,a.clone())},i={yard:0,office:10.6,billing:21};[{id:"farrier",at:t.farrier,off:[4,-242],to:t.recPort,band:{x:"left",y:"top"},o:{tile:"health",tileTitle:"Health and farrier",kicker:"Farrier",title:"New plates",sub:"Northern Lark",amount:"\xA395.00"}},{id:"vet",at:t.vet,off:[-100,-110],to:t.recPort,band:{x:"left",y:"bottom"},o:{tile:"health",tileTitle:"Health and farrier",kicker:"Vet",title:"Flu jab",sub:"Northern Lark",amount:"\xA368.00"}},{id:"transport",at:t.box,off:[-18,-160],to:t.recPort,band:{x:1010,y:"bottom"},o:{tile:"extras",tileTitle:"Extras from the yard",kicker:"Transport",title:"Horsebox to Kempton",sub:"Northern Lark",amount:"\xA385.00"}},{id:"entry",at:t.entry,off:[119,162],to:t.workPort,band:{x:"left",y:"bottom"},o:{tile:"extras",tileTitle:"Extras from the yard",kicker:"Race entry",title:"Kempton 3:15",sub:"Northern Lark \xB7 Sat 19",amount:"\xA372.00"}}].forEach((o,a)=>{let l=.3+a*2.6;s.add({id:o.id,cards:[Wf(o.o,0),Wf(o.o,1)],anchor:e(o.at),off:o.off,band:o.band,t:[l,l+4.2],swap:[[l+1.5,1]]}),s.addPacket(n(o.at,o.to,7),l+1.6,l+3.4)}),s.add({id:"plan",cards:[mg()],anchor:e(t.board),off:[-81,-204],band:{x:"right",y:"top",edge:1690},t:[10.6,15.2]}),s.add({id:"bill",cards:[Xf(0),Xf(1)],anchor:e(t.billPort),off:[185,-101],band:{x:"right",y:"bottom"},t:[13.2,18.6],travel:{curve:t.supplyCurve,t0:13.4,t1:15.4,off0:[0,-50]},swap:[[16,1]]}),s.add({id:"update",cards:[gg()],anchor:e(t.ownersMid),off:[119,-115],band:{x:"right",y:"top",edge:1690},t:[18.8,22.6],travel:{curve:t.updateCurve,t0:18.9,t1:20.9,off0:[0,-54]}}),s.add({id:"split",cards:[vg()],anchor:e(t.laptop),off:[-261,85],band:{x:1010,y:"bottom"},t:[21,24.4]}),t.owners.forEach((o,a)=>s.addPacket(o.curve,22.2+a*.25,23.2+a*.25)),s.add({id:"owners",cards:[0,1,2,3].map(_g),anchor:e(t.ownersMid),off:[119,-122],band:{x:"right",y:"top",edge:1690},t:[23.1,30],swap:[[25.9,1],[26.7,2],[27.4,3]]}),s.addPacket(n(t.owners[0].anchor,t.phone,3),25,25.9),s.add({id:"pay",cards:[yg()],anchor:e(t.phone),off:[-20,240],band:{x:"right",y:"bottom"},t:[25.7,29],onUpdate:t.onPay}),s.addPacket(n(t.phone,t.xero,4),27.6,28.6),s.add({id:"sync",cards:[Mg()],anchor:e(t.xero),off:[-173,-74],band:{x:1010,y:"bottom"},t:[28.4,31.5]}),s.addTag("yard",1,"Yard & gallops","Costs logged as they happen",t.tagYard),s.addTag("office",2,"Office","Race plans \xB7 bills in \xB7 owner updates",t.tagOffice),s.addTag("billing",3,"Billing & owners","Bills split \xB7 owners invoiced \xB7 paid",t.tagBilling),s.setSections(Object.entries(i))}var Rs={name:"CopyShader",uniforms:{tDiffuse:{value:null},opacity:{value:1}},vertexShader:`

		varying vec2 vUv;

		void main() {

			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );

		}`,fragmentShader:`

		uniform float opacity;

		uniform sampler2D tDiffuse;

		varying vec2 vUv;

		void main() {

			vec4 texel = texture2D( tDiffuse, vUv );
			gl_FragColor = opacity * texel;


		}`};var An=class{constructor(){this.isPass=!0,this.enabled=!0,this.needsSwap=!0,this.clear=!1,this.renderToScreen=!1}setSize(){}render(){console.error("THREE.Pass: .render() must be implemented in derived pass.")}dispose(){}},mS=new xi(-1,1,1,-1,0,1),Zf=class extends $t{constructor(){super(),this.setAttribute("position",new kt([-1,3,0,-1,-1,0,3,-1,0],3)),this.setAttribute("uv",new kt([0,2,0,0,2,0],2))}},gS=new Zf,Ti=class{constructor(t){this._mesh=new zt(gS,t)}dispose(){this._mesh.geometry.dispose()}render(t){t.render(this._mesh,mS)}get material(){return this._mesh.material}set material(t){this._mesh.material=t}};var wi=class extends An{constructor(t,e){super(),this.textureID=e!==void 0?e:"tDiffuse",t instanceof Te?(this.uniforms=t.uniforms,this.material=t):t&&(this.uniforms=En.clone(t.uniforms),this.material=new Te({name:t.name!==void 0?t.name:"unspecified",defines:Object.assign({},t.defines),uniforms:this.uniforms,vertexShader:t.vertexShader,fragmentShader:t.fragmentShader})),this.fsQuad=new Ti(this.material)}render(t,e,n){this.uniforms[this.textureID]&&(this.uniforms[this.textureID].value=n.texture),this.fsQuad.material=this.material,this.renderToScreen?(t.setRenderTarget(null),this.fsQuad.render(t)):(t.setRenderTarget(e),this.clear&&t.clear(t.autoClearColor,t.autoClearDepth,t.autoClearStencil),this.fsQuad.render(t))}dispose(){this.material.dispose(),this.fsQuad.dispose()}};var Va=class extends An{constructor(t,e){super(),this.scene=t,this.camera=e,this.clear=!0,this.needsSwap=!1,this.inverse=!1}render(t,e,n){let i=t.getContext(),r=t.state;r.buffers.color.setMask(!1),r.buffers.depth.setMask(!1),r.buffers.color.setLocked(!0),r.buffers.depth.setLocked(!0);let o,a;this.inverse?(o=0,a=1):(o=1,a=0),r.buffers.stencil.setTest(!0),r.buffers.stencil.setOp(i.REPLACE,i.REPLACE,i.REPLACE),r.buffers.stencil.setFunc(i.ALWAYS,o,4294967295),r.buffers.stencil.setClear(a),r.buffers.stencil.setLocked(!0),t.setRenderTarget(n),this.clear&&t.clear(),t.render(this.scene,this.camera),t.setRenderTarget(e),this.clear&&t.clear(),t.render(this.scene,this.camera),r.buffers.color.setLocked(!1),r.buffers.depth.setLocked(!1),r.buffers.color.setMask(!0),r.buffers.depth.setMask(!0),r.buffers.stencil.setLocked(!1),r.buffers.stencil.setFunc(i.EQUAL,1,4294967295),r.buffers.stencil.setOp(i.KEEP,i.KEEP,i.KEEP),r.buffers.stencil.setLocked(!0)}},Xh=class extends An{constructor(){super(),this.needsSwap=!1}render(t){t.state.buffers.stencil.setLocked(!1),t.state.buffers.stencil.setTest(!1)}};var Yh=class{constructor(t,e){if(this.renderer=t,this._pixelRatio=t.getPixelRatio(),e===void 0){let n=t.getSize(new nt);this._width=n.width,this._height=n.height,e=new Ue(this._width*this._pixelRatio,this._height*this._pixelRatio,{type:fn}),e.texture.name="EffectComposer.rt1"}else this._width=e.width,this._height=e.height;this.renderTarget1=e,this.renderTarget2=e.clone(),this.renderTarget2.texture.name="EffectComposer.rt2",this.writeBuffer=this.renderTarget1,this.readBuffer=this.renderTarget2,this.renderToScreen=!0,this.passes=[],this.copyPass=new wi(Rs),this.copyPass.material.blending=Ke,this.clock=new bs}swapBuffers(){let t=this.readBuffer;this.readBuffer=this.writeBuffer,this.writeBuffer=t}addPass(t){this.passes.push(t),t.setSize(this._width*this._pixelRatio,this._height*this._pixelRatio)}insertPass(t,e){this.passes.splice(e,0,t),t.setSize(this._width*this._pixelRatio,this._height*this._pixelRatio)}removePass(t){let e=this.passes.indexOf(t);e!==-1&&this.passes.splice(e,1)}isLastEnabledPass(t){for(let e=t+1;e<this.passes.length;e++)if(this.passes[e].enabled)return!1;return!0}render(t){t===void 0&&(t=this.clock.getDelta());let e=this.renderer.getRenderTarget(),n=!1;for(let i=0,r=this.passes.length;i<r;i++){let o=this.passes[i];if(o.enabled!==!1){if(o.renderToScreen=this.renderToScreen&&this.isLastEnabledPass(i),o.render(this.renderer,this.writeBuffer,this.readBuffer,t,n),o.needsSwap){if(n){let a=this.renderer.getContext(),l=this.renderer.state.buffers.stencil;l.setFunc(a.NOTEQUAL,1,4294967295),this.copyPass.render(this.renderer,this.writeBuffer,this.readBuffer,t),l.setFunc(a.EQUAL,1,4294967295)}this.swapBuffers()}Va!==void 0&&(o instanceof Va?n=!0:o instanceof Xh&&(n=!1))}}this.renderer.setRenderTarget(e)}reset(t){if(t===void 0){let e=this.renderer.getSize(new nt);this._pixelRatio=this.renderer.getPixelRatio(),this._width=e.width,this._height=e.height,t=this.renderTarget1.clone(),t.setSize(this._width*this._pixelRatio,this._height*this._pixelRatio)}this.renderTarget1.dispose(),this.renderTarget2.dispose(),this.renderTarget1=t,this.renderTarget2=t.clone(),this.writeBuffer=this.renderTarget1,this.readBuffer=this.renderTarget2}setSize(t,e){this._width=t,this._height=e;let n=this._width*this._pixelRatio,i=this._height*this._pixelRatio;this.renderTarget1.setSize(n,i),this.renderTarget2.setSize(n,i);for(let r=0;r<this.passes.length;r++)this.passes[r].setSize(n,i)}setPixelRatio(t){this._pixelRatio=t,this.setSize(this._width,this._height)}dispose(){this.renderTarget1.dispose(),this.renderTarget2.dispose(),this.copyPass.dispose()}};var bo=class extends An{constructor(t,e,n=null,i=null,r=null){super(),this.scene=t,this.camera=e,this.overrideMaterial=n,this.clearColor=i,this.clearAlpha=r,this.clear=!0,this.clearDepth=!1,this.needsSwap=!1,this._oldClearColor=new Mt}render(t,e,n){let i=t.autoClear;t.autoClear=!1;let r,o;this.overrideMaterial!==null&&(o=this.scene.overrideMaterial,this.scene.overrideMaterial=this.overrideMaterial),this.clearColor!==null&&(t.getClearColor(this._oldClearColor),t.setClearColor(this.clearColor,t.getClearAlpha())),this.clearAlpha!==null&&(r=t.getClearAlpha(),t.setClearAlpha(this.clearAlpha)),this.clearDepth==!0&&t.clearDepth(),t.setRenderTarget(this.renderToScreen?null:n),this.clear===!0&&t.clear(t.autoClearColor,t.autoClearDepth,t.autoClearStencil),t.render(this.scene,this.camera),this.clearColor!==null&&t.setClearColor(this._oldClearColor),this.clearAlpha!==null&&t.setClearAlpha(r),this.overrideMaterial!==null&&(this.scene.overrideMaterial=o),t.autoClear=i}};var Dg={name:"OutputShader",uniforms:{tDiffuse:{value:null},toneMappingExposure:{value:1}},vertexShader:`
		precision highp float;

		uniform mat4 modelViewMatrix;
		uniform mat4 projectionMatrix;

		attribute vec3 position;
		attribute vec2 uv;

		varying vec2 vUv;

		void main() {

			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );

		}`,fragmentShader:`
	
		precision highp float;

		uniform sampler2D tDiffuse;

		#include <tonemapping_pars_fragment>
		#include <colorspace_pars_fragment>

		varying vec2 vUv;

		void main() {

			gl_FragColor = texture2D( tDiffuse, vUv );

			// tone mapping

			#ifdef LINEAR_TONE_MAPPING

				gl_FragColor.rgb = LinearToneMapping( gl_FragColor.rgb );

			#elif defined( REINHARD_TONE_MAPPING )

				gl_FragColor.rgb = ReinhardToneMapping( gl_FragColor.rgb );

			#elif defined( CINEON_TONE_MAPPING )

				gl_FragColor.rgb = CineonToneMapping( gl_FragColor.rgb );

			#elif defined( ACES_FILMIC_TONE_MAPPING )

				gl_FragColor.rgb = ACESFilmicToneMapping( gl_FragColor.rgb );

			#elif defined( AGX_TONE_MAPPING )

				gl_FragColor.rgb = AgXToneMapping( gl_FragColor.rgb );

			#elif defined( NEUTRAL_TONE_MAPPING )

				gl_FragColor.rgb = NeutralToneMapping( gl_FragColor.rgb );

			#endif

			// color space

			#ifdef SRGB_TRANSFER

				gl_FragColor = sRGBTransferOETF( gl_FragColor );

			#endif

		}`};var qh=class extends An{constructor(){super();let t=Dg;this.uniforms=En.clone(t.uniforms),this.material=new no({name:t.name,uniforms:this.uniforms,vertexShader:t.vertexShader,fragmentShader:t.fragmentShader}),this.fsQuad=new Ti(this.material),this._outputColorSpace=null,this._toneMapping=null}render(t,e,n){this.uniforms.tDiffuse.value=n.texture,this.uniforms.toneMappingExposure.value=t.toneMappingExposure,(this._outputColorSpace!==t.outputColorSpace||this._toneMapping!==t.toneMapping)&&(this._outputColorSpace=t.outputColorSpace,this._toneMapping=t.toneMapping,this.material.defines={},fe.getTransfer(this._outputColorSpace)===_e&&(this.material.defines.SRGB_TRANSFER=""),this._toneMapping===_h?this.material.defines.LINEAR_TONE_MAPPING="":this._toneMapping===yh?this.material.defines.REINHARD_TONE_MAPPING="":this._toneMapping===Mh?this.material.defines.CINEON_TONE_MAPPING="":this._toneMapping===bh?this.material.defines.ACES_FILMIC_TONE_MAPPING="":this._toneMapping===Sh?this.material.defines.AGX_TONE_MAPPING="":this._toneMapping===lo&&(this.material.defines.NEUTRAL_TONE_MAPPING=""),this.material.needsUpdate=!0),this.renderToScreen===!0?(t.setRenderTarget(null),this.fsQuad.render(t)):(t.setRenderTarget(e),this.clear&&t.clear(t.autoClearColor,t.autoClearDepth,t.autoClearStencil),this.fsQuad.render(t))}dispose(){this.material.dispose(),this.fsQuad.dispose()}};var Ga={name:"GTAOShader",defines:{PERSPECTIVE_CAMERA:1,SAMPLES:16,NORMAL_VECTOR_TYPE:1,DEPTH_SWIZZLING:"x",SCREEN_SPACE_RADIUS:0,SCREEN_SPACE_RADIUS_SCALE:100,SCENE_CLIP_BOX:0},uniforms:{tNormal:{value:null},tDepth:{value:null},tNoise:{value:null},resolution:{value:new nt},cameraNear:{value:null},cameraFar:{value:null},cameraProjectionMatrix:{value:new Xt},cameraProjectionMatrixInverse:{value:new Xt},cameraWorldMatrix:{value:new Xt},radius:{value:.25},distanceExponent:{value:1},thickness:{value:1},distanceFallOff:{value:1},scale:{value:1},sceneBoxMin:{value:new w(-1,-1,-1)},sceneBoxMax:{value:new w(1,1,1)}},vertexShader:`

		varying vec2 vUv;

		void main() {
			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
		}`,fragmentShader:`
		varying vec2 vUv;
		uniform highp sampler2D tNormal;
		uniform highp sampler2D tDepth;
		uniform sampler2D tNoise;
		uniform vec2 resolution;
		uniform float cameraNear;
		uniform float cameraFar;
		uniform mat4 cameraProjectionMatrix;
		uniform mat4 cameraProjectionMatrixInverse;		
		uniform mat4 cameraWorldMatrix;
		uniform float radius;
		uniform float distanceExponent;
		uniform float thickness;
		uniform float distanceFallOff;
		uniform float scale;
		#if SCENE_CLIP_BOX == 1
			uniform vec3 sceneBoxMin;
			uniform vec3 sceneBoxMax;
		#endif
		
		#include <common>
		#include <packing>

		#ifndef FRAGMENT_OUTPUT
		#define FRAGMENT_OUTPUT vec4(vec3(ao), 1.)
		#endif

		vec3 getViewPosition(const in vec2 screenPosition, const in float depth) {
			vec4 clipSpacePosition = vec4(vec3(screenPosition, depth) * 2.0 - 1.0, 1.0);
			vec4 viewSpacePosition = cameraProjectionMatrixInverse * clipSpacePosition;
			return viewSpacePosition.xyz / viewSpacePosition.w;
		}

		float getDepth(const vec2 uv) {  
			return textureLod(tDepth, uv.xy, 0.0).DEPTH_SWIZZLING;
		}

		float fetchDepth(const ivec2 uv) {   
			return texelFetch(tDepth, uv.xy, 0).DEPTH_SWIZZLING;
		}

		float getViewZ(const in float depth) {
			#if PERSPECTIVE_CAMERA == 1
				return perspectiveDepthToViewZ(depth, cameraNear, cameraFar);
			#else
				return orthographicDepthToViewZ(depth, cameraNear, cameraFar);
			#endif
		}

		vec3 computeNormalFromDepth(const vec2 uv) {
			vec2 size = vec2(textureSize(tDepth, 0));
			ivec2 p = ivec2(uv * size);
			float c0 = fetchDepth(p);
			float l2 = fetchDepth(p - ivec2(2, 0));
			float l1 = fetchDepth(p - ivec2(1, 0));
			float r1 = fetchDepth(p + ivec2(1, 0));
			float r2 = fetchDepth(p + ivec2(2, 0));
			float b2 = fetchDepth(p - ivec2(0, 2));
			float b1 = fetchDepth(p - ivec2(0, 1));
			float t1 = fetchDepth(p + ivec2(0, 1));
			float t2 = fetchDepth(p + ivec2(0, 2));
			float dl = abs((2.0 * l1 - l2) - c0);
			float dr = abs((2.0 * r1 - r2) - c0);
			float db = abs((2.0 * b1 - b2) - c0);
			float dt = abs((2.0 * t1 - t2) - c0);
			vec3 ce = getViewPosition(uv, c0).xyz;
			vec3 dpdx = (dl < dr) ? ce - getViewPosition((uv - vec2(1.0 / size.x, 0.0)), l1).xyz : -ce + getViewPosition((uv + vec2(1.0 / size.x, 0.0)), r1).xyz;
			vec3 dpdy = (db < dt) ? ce - getViewPosition((uv - vec2(0.0, 1.0 / size.y)), b1).xyz : -ce + getViewPosition((uv + vec2(0.0, 1.0 / size.y)), t1).xyz;
			return normalize(cross(dpdx, dpdy));
		}

		vec3 getViewNormal(const vec2 uv) {
			#if NORMAL_VECTOR_TYPE == 2
				return normalize(textureLod(tNormal, uv, 0.).rgb);
			#elif NORMAL_VECTOR_TYPE == 1
				return unpackRGBToNormal(textureLod(tNormal, uv, 0.).rgb);
			#else
				return computeNormalFromDepth(uv);
			#endif
		}

		vec3 getSceneUvAndDepth(vec3 sampleViewPos) {
			vec4 sampleClipPos = cameraProjectionMatrix * vec4(sampleViewPos, 1.);
			vec2 sampleUv = sampleClipPos.xy / sampleClipPos.w * 0.5 + 0.5;
			float sampleSceneDepth = getDepth(sampleUv);
			return vec3(sampleUv, sampleSceneDepth);
		}
		
		void main() {
			float depth = getDepth(vUv.xy);
			if (depth >= 1.0) {
				discard;
				return;
			}
			vec3 viewPos = getViewPosition(vUv, depth);
			vec3 viewNormal = getViewNormal(vUv);

			float radiusToUse = radius;
			float distanceFalloffToUse = thickness;
			#if SCREEN_SPACE_RADIUS == 1
				float radiusScale = getViewPosition(vec2(0.5 + float(SCREEN_SPACE_RADIUS_SCALE) / resolution.x, 0.0), depth).x;
				radiusToUse *= radiusScale;
				distanceFalloffToUse *= radiusScale;
			#endif

			#if SCENE_CLIP_BOX == 1
				vec3 worldPos = (cameraWorldMatrix * vec4(viewPos, 1.0)).xyz;
				float boxDistance = length(max(vec3(0.0), max(sceneBoxMin - worldPos, worldPos - sceneBoxMax)));
				if (boxDistance > radiusToUse) {
					discard;
					return;
				}
			#endif
			
			vec2 noiseResolution = vec2(textureSize(tNoise, 0));
			vec2 noiseUv = vUv * resolution / noiseResolution;
			vec4 noiseTexel = textureLod(tNoise, noiseUv, 0.0);
			vec3 randomVec = noiseTexel.xyz * 2.0 - 1.0;
			vec3 tangent = normalize(vec3(randomVec.xy, 0.));
			vec3 bitangent = vec3(-tangent.y, tangent.x, 0.);
			mat3 kernelMatrix = mat3(tangent, bitangent, vec3(0., 0., 1.));

			const int DIRECTIONS = SAMPLES < 30 ? 3 : 5;
			const int STEPS = (SAMPLES + DIRECTIONS - 1) / DIRECTIONS;
			float ao = 0.0;
			for (int i = 0; i < DIRECTIONS; ++i) {
				
				float angle = float(i) / float(DIRECTIONS) * PI;
				vec4 sampleDir = vec4(cos(angle), sin(angle), 0., 0.5 + 0.5 * noiseTexel.w); 
				sampleDir.xyz = normalize(kernelMatrix * sampleDir.xyz);

				vec3 viewDir = normalize(-viewPos.xyz);
				vec3 sliceBitangent = normalize(cross(sampleDir.xyz, viewDir));
				vec3 sliceTangent = cross(sliceBitangent, viewDir);
				vec3 normalInSlice = normalize(viewNormal - sliceBitangent * dot(viewNormal, sliceBitangent));
				
				vec3 tangentToNormalInSlice = cross(normalInSlice, sliceBitangent);
				vec2 cosHorizons = vec2(dot(viewDir, tangentToNormalInSlice), dot(viewDir, -tangentToNormalInSlice));
				
				for (int j = 0; j < STEPS; ++j) {
					vec3 sampleViewOffset = sampleDir.xyz * radiusToUse * sampleDir.w * pow(float(j + 1) / float(STEPS), distanceExponent);	

					vec3 sampleSceneUvDepth = getSceneUvAndDepth(viewPos + sampleViewOffset);
					vec3 sampleSceneViewPos = getViewPosition(sampleSceneUvDepth.xy, sampleSceneUvDepth.z);
					vec3 viewDelta = sampleSceneViewPos - viewPos;
					if (abs(viewDelta.z) < thickness) {
						float sampleCosHorizon = dot(viewDir, normalize(viewDelta));
						cosHorizons.x += max(0., (sampleCosHorizon - cosHorizons.x) * mix(1., 2. / float(j + 2), distanceFallOff));
					}		

					sampleSceneUvDepth = getSceneUvAndDepth(viewPos - sampleViewOffset);
					sampleSceneViewPos = getViewPosition(sampleSceneUvDepth.xy, sampleSceneUvDepth.z);
					viewDelta = sampleSceneViewPos - viewPos;
					if (abs(viewDelta.z) < thickness) {
						float sampleCosHorizon = dot(viewDir, normalize(viewDelta));
						cosHorizons.y += max(0., (sampleCosHorizon - cosHorizons.y) * mix(1., 2. / float(j + 2), distanceFallOff));
					}
				}

				vec2 sinHorizons = sqrt(1. - cosHorizons * cosHorizons);
				float nx = dot(normalInSlice, sliceTangent);
				float ny = dot(normalInSlice, viewDir);
				float nxb = 1. / 2. * (acos(cosHorizons.y) - acos(cosHorizons.x) + sinHorizons.x * cosHorizons.x - sinHorizons.y * cosHorizons.y);
				float nyb = 1. / 2. * (2. - cosHorizons.x * cosHorizons.x - cosHorizons.y * cosHorizons.y);
				float occlusion = nx * nxb + ny * nyb;
				ao += occlusion;
			}

			ao = clamp(ao / float(DIRECTIONS), 0., 1.);		
		#if SCENE_CLIP_BOX == 1
			ao = mix(ao, 1., smoothstep(0., radiusToUse, boxDistance));
		#endif
			ao = pow(ao, scale);

			gl_FragColor = FRAGMENT_OUTPUT;
		}`},Wa={name:"GTAODepthShader",defines:{PERSPECTIVE_CAMERA:1},uniforms:{tDepth:{value:null},cameraNear:{value:null},cameraFar:{value:null}},vertexShader:`
		varying vec2 vUv;

		void main() {
			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
		}`,fragmentShader:`
		uniform sampler2D tDepth;
		uniform float cameraNear;
		uniform float cameraFar;
		varying vec2 vUv;

		#include <packing>

		float getLinearDepth( const in vec2 screenPosition ) {
			#if PERSPECTIVE_CAMERA == 1
				float fragCoordZ = texture2D( tDepth, screenPosition ).x;
				float viewZ = perspectiveDepthToViewZ( fragCoordZ, cameraNear, cameraFar );
				return viewZToOrthographicDepth( viewZ, cameraNear, cameraFar );
			#else
				return texture2D( tDepth, screenPosition ).x;
			#endif
		}

		void main() {
			float depth = getLinearDepth( vUv );
			gl_FragColor = vec4( vec3( 1.0 - depth ), 1.0 );

		}`},Zh={name:"GTAOBlendShader",uniforms:{tDiffuse:{value:null},intensity:{value:1}},vertexShader:`
		varying vec2 vUv;

		void main() {
			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
		}`,fragmentShader:`
		uniform float intensity;
		uniform sampler2D tDiffuse;
		varying vec2 vUv;

		void main() {
			vec4 texel = texture2D( tDiffuse, vUv );
			gl_FragColor = vec4(mix(vec3(1.), texel.rgb, intensity), texel.a);
		}`};function Lg(s=5){let t=Math.floor(s)%2===0?Math.floor(s)+1:Math.floor(s),e=xS(t),n=e.length,i=new Uint8Array(n*4);for(let o=0;o<n;++o){let a=e[o],l=2*Math.PI*a/n,c=new w(Math.cos(l),Math.sin(l),0).normalize();i[o*4]=(c.x*.5+.5)*255,i[o*4+1]=(c.y*.5+.5)*255,i[o*4+2]=127,i[o*4+3]=255}let r=new vn(i,t,t);return r.wrapS=Sn,r.wrapT=Sn,r.needsUpdate=!0,r}function xS(s){let t=Math.floor(s)%2===0?Math.floor(s)+1:Math.floor(s),e=t*t,n=Array(e).fill(0),i=Math.floor(t/2),r=t-1;for(let o=1;o<=e;){if(i===-1&&r===t?(r=t-2,i=0):(r===t&&(r=0),i<0&&(i=t-1)),n[i*t+r]!==0){r-=2,i++;continue}else n[i*t+r]=o++;r++,i--}return n}var Xa={name:"PoissonDenoiseShader",defines:{SAMPLES:16,SAMPLE_VECTORS:Jf(16,2,1),NORMAL_VECTOR_TYPE:1,DEPTH_VALUE_SOURCE:0},uniforms:{tDiffuse:{value:null},tNormal:{value:null},tDepth:{value:null},tNoise:{value:null},resolution:{value:new nt},cameraProjectionMatrixInverse:{value:new Xt},lumaPhi:{value:5},depthPhi:{value:5},normalPhi:{value:5},radius:{value:4},index:{value:0}},vertexShader:`

		varying vec2 vUv;

		void main() {
			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
		}`,fragmentShader:`

		varying vec2 vUv;

		uniform sampler2D tDiffuse;
		uniform sampler2D tNormal;
		uniform sampler2D tDepth;
		uniform sampler2D tNoise;
		uniform vec2 resolution;
		uniform mat4 cameraProjectionMatrixInverse;
		uniform float lumaPhi;
		uniform float depthPhi;
		uniform float normalPhi;
		uniform float radius;
		uniform int index;
		
		#include <common>
		#include <packing>

		#ifndef SAMPLE_LUMINANCE
		#define SAMPLE_LUMINANCE dot(vec3(0.2125, 0.7154, 0.0721), a)
		#endif

		#ifndef FRAGMENT_OUTPUT
		#define FRAGMENT_OUTPUT vec4(denoised, 1.)
		#endif

		float getLuminance(const in vec3 a) {
			return SAMPLE_LUMINANCE;
		}

		const vec3 poissonDisk[SAMPLES] = SAMPLE_VECTORS;

		vec3 getViewPosition(const in vec2 screenPosition, const in float depth) {
			vec4 clipSpacePosition = vec4(vec3(screenPosition, depth) * 2.0 - 1.0, 1.0);
			vec4 viewSpacePosition = cameraProjectionMatrixInverse * clipSpacePosition;
			return viewSpacePosition.xyz / viewSpacePosition.w;
		}
		
		float getDepth(const vec2 uv) {
		#if DEPTH_VALUE_SOURCE == 1    
			return textureLod(tDepth, uv.xy, 0.0).a;
		#else
			return textureLod(tDepth, uv.xy, 0.0).r;
		#endif
		}

		float fetchDepth(const ivec2 uv) {
			#if DEPTH_VALUE_SOURCE == 1    
				return texelFetch(tDepth, uv.xy, 0).a;
			#else
				return texelFetch(tDepth, uv.xy, 0).r;
			#endif
		}

		vec3 computeNormalFromDepth(const vec2 uv) {
			vec2 size = vec2(textureSize(tDepth, 0));
			ivec2 p = ivec2(uv * size);
			float c0 = fetchDepth(p);
			float l2 = fetchDepth(p - ivec2(2, 0));
			float l1 = fetchDepth(p - ivec2(1, 0));
			float r1 = fetchDepth(p + ivec2(1, 0));
			float r2 = fetchDepth(p + ivec2(2, 0));
			float b2 = fetchDepth(p - ivec2(0, 2));
			float b1 = fetchDepth(p - ivec2(0, 1));
			float t1 = fetchDepth(p + ivec2(0, 1));
			float t2 = fetchDepth(p + ivec2(0, 2));
			float dl = abs((2.0 * l1 - l2) - c0);
			float dr = abs((2.0 * r1 - r2) - c0);
			float db = abs((2.0 * b1 - b2) - c0);
			float dt = abs((2.0 * t1 - t2) - c0);
			vec3 ce = getViewPosition(uv, c0).xyz;
			vec3 dpdx = (dl < dr) ?  ce - getViewPosition((uv - vec2(1.0 / size.x, 0.0)), l1).xyz
									: -ce + getViewPosition((uv + vec2(1.0 / size.x, 0.0)), r1).xyz;
			vec3 dpdy = (db < dt) ?  ce - getViewPosition((uv - vec2(0.0, 1.0 / size.y)), b1).xyz
									: -ce + getViewPosition((uv + vec2(0.0, 1.0 / size.y)), t1).xyz;
			return normalize(cross(dpdx, dpdy));
		}

		vec3 getViewNormal(const vec2 uv) {
		#if NORMAL_VECTOR_TYPE == 2
			return normalize(textureLod(tNormal, uv, 0.).rgb);
		#elif NORMAL_VECTOR_TYPE == 1
			return unpackRGBToNormal(textureLod(tNormal, uv, 0.).rgb);
		#else
			return computeNormalFromDepth(uv);
		#endif
		}

		void denoiseSample(in vec3 center, in vec3 viewNormal, in vec3 viewPos, in vec2 sampleUv, inout vec3 denoised, inout float totalWeight) {
			vec4 sampleTexel = textureLod(tDiffuse, sampleUv, 0.0);
			float sampleDepth = getDepth(sampleUv);
			vec3 sampleNormal = getViewNormal(sampleUv);
			vec3 neighborColor = sampleTexel.rgb;
			vec3 viewPosSample = getViewPosition(sampleUv, sampleDepth);
			
			float normalDiff = dot(viewNormal, sampleNormal);
			float normalSimilarity = pow(max(normalDiff, 0.), normalPhi);
			float lumaDiff = abs(getLuminance(neighborColor) - getLuminance(center));
			float lumaSimilarity = max(1.0 - lumaDiff / lumaPhi, 0.0);
			float depthDiff = abs(dot(viewPos - viewPosSample, viewNormal));
			float depthSimilarity = max(1. - depthDiff / depthPhi, 0.);
			float w = lumaSimilarity * depthSimilarity * normalSimilarity;
		
			denoised += w * neighborColor;
			totalWeight += w;
		}
		
		void main() {
			float depth = getDepth(vUv.xy);	
			vec3 viewNormal = getViewNormal(vUv);	
			if (depth == 1. || dot(viewNormal, viewNormal) == 0.) {
				discard;
				return;
			}
			vec4 texel = textureLod(tDiffuse, vUv, 0.0);
			vec3 center = texel.rgb;
			vec3 viewPos = getViewPosition(vUv, depth);

			vec2 noiseResolution = vec2(textureSize(tNoise, 0));
			vec2 noiseUv = vUv * resolution / noiseResolution;
			vec4 noiseTexel = textureLod(tNoise, noiseUv, 0.0);
      		vec2 noiseVec = vec2(sin(noiseTexel[index % 4] * 2. * PI), cos(noiseTexel[index % 4] * 2. * PI));
    		mat2 rotationMatrix = mat2(noiseVec.x, -noiseVec.y, noiseVec.x, noiseVec.y);
		
			float totalWeight = 1.0;
			vec3 denoised = texel.rgb;
			for (int i = 0; i < SAMPLES; i++) {
				vec3 sampleDir = poissonDisk[i];
				vec2 offset = rotationMatrix * (sampleDir.xy * (1. + sampleDir.z * (radius - 1.)) / resolution);
				vec2 sampleUv = vUv + offset;
				denoiseSample(center, viewNormal, viewPos, sampleUv, denoised, totalWeight);
			}
		
			if (totalWeight > 0.) { 
				denoised /= totalWeight;
			}
			gl_FragColor = FRAGMENT_OUTPUT;
		}`};function Jf(s,t,e){let n=vS(s,t,e),i="vec3[SAMPLES](";for(let r=0;r<s;r++){let o=n[r];i+=`vec3(${o.x}, ${o.y}, ${o.z})${r<s-1?",":")"}`}return i}function vS(s,t,e){let n=[];for(let i=0;i<s;i++){let r=2*Math.PI*t*i/s,o=Math.pow(i/(s-1),e);n.push(new w(Math.cos(r),Math.sin(r),o))}return n}var Jh=class{constructor(t=Math){this.grad3=[[1,1,0],[-1,1,0],[1,-1,0],[-1,-1,0],[1,0,1],[-1,0,1],[1,0,-1],[-1,0,-1],[0,1,1],[0,-1,1],[0,1,-1],[0,-1,-1]],this.grad4=[[0,1,1,1],[0,1,1,-1],[0,1,-1,1],[0,1,-1,-1],[0,-1,1,1],[0,-1,1,-1],[0,-1,-1,1],[0,-1,-1,-1],[1,0,1,1],[1,0,1,-1],[1,0,-1,1],[1,0,-1,-1],[-1,0,1,1],[-1,0,1,-1],[-1,0,-1,1],[-1,0,-1,-1],[1,1,0,1],[1,1,0,-1],[1,-1,0,1],[1,-1,0,-1],[-1,1,0,1],[-1,1,0,-1],[-1,-1,0,1],[-1,-1,0,-1],[1,1,1,0],[1,1,-1,0],[1,-1,1,0],[1,-1,-1,0],[-1,1,1,0],[-1,1,-1,0],[-1,-1,1,0],[-1,-1,-1,0]],this.p=[];for(let e=0;e<256;e++)this.p[e]=Math.floor(t.random()*256);this.perm=[];for(let e=0;e<512;e++)this.perm[e]=this.p[e&255];this.simplex=[[0,1,2,3],[0,1,3,2],[0,0,0,0],[0,2,3,1],[0,0,0,0],[0,0,0,0],[0,0,0,0],[1,2,3,0],[0,2,1,3],[0,0,0,0],[0,3,1,2],[0,3,2,1],[0,0,0,0],[0,0,0,0],[0,0,0,0],[1,3,2,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[1,2,0,3],[0,0,0,0],[1,3,0,2],[0,0,0,0],[0,0,0,0],[0,0,0,0],[2,3,0,1],[2,3,1,0],[1,0,2,3],[1,0,3,2],[0,0,0,0],[0,0,0,0],[0,0,0,0],[2,0,3,1],[0,0,0,0],[2,1,3,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[2,0,1,3],[0,0,0,0],[0,0,0,0],[0,0,0,0],[3,0,1,2],[3,0,2,1],[0,0,0,0],[3,1,2,0],[2,1,0,3],[0,0,0,0],[0,0,0,0],[0,0,0,0],[3,1,0,2],[0,0,0,0],[3,2,0,1],[3,2,1,0]]}dot(t,e,n){return t[0]*e+t[1]*n}dot3(t,e,n,i){return t[0]*e+t[1]*n+t[2]*i}dot4(t,e,n,i,r){return t[0]*e+t[1]*n+t[2]*i+t[3]*r}noise(t,e){let n,i,r,o=.5*(Math.sqrt(3)-1),a=(t+e)*o,l=Math.floor(t+a),c=Math.floor(e+a),h=(3-Math.sqrt(3))/6,u=(l+c)*h,d=l-u,f=c-u,m=t-d,x=e-f,g,p;m>x?(g=1,p=0):(g=0,p=1);let y=m-g+h,_=x-p+h,v=m-1+2*h,R=x-1+2*h,E=l&255,A=c&255,C=this.perm[E+this.perm[A]]%12,S=this.perm[E+g+this.perm[A+p]]%12,M=this.perm[E+1+this.perm[A+1]]%12,D=.5-m*m-x*x;D<0?n=0:(D*=D,n=D*D*this.dot(this.grad3[C],m,x));let V=.5-y*y-_*_;V<0?i=0:(V*=V,i=V*V*this.dot(this.grad3[S],y,_));let F=.5-v*v-R*R;return F<0?r=0:(F*=F,r=F*F*this.dot(this.grad3[M],v,R)),70*(n+i+r)}noise3d(t,e,n){let i,r,o,a,c=(t+e+n)*.3333333333333333,h=Math.floor(t+c),u=Math.floor(e+c),d=Math.floor(n+c),f=1/6,m=(h+u+d)*f,x=h-m,g=u-m,p=d-m,y=t-x,_=e-g,v=n-p,R,E,A,C,S,M;y>=_?_>=v?(R=1,E=0,A=0,C=1,S=1,M=0):y>=v?(R=1,E=0,A=0,C=1,S=0,M=1):(R=0,E=0,A=1,C=1,S=0,M=1):_<v?(R=0,E=0,A=1,C=0,S=1,M=1):y<v?(R=0,E=1,A=0,C=0,S=1,M=1):(R=0,E=1,A=0,C=1,S=1,M=0);let D=y-R+f,V=_-E+f,F=v-A+f,K=y-C+2*f,$=_-S+2*f,U=v-M+2*f,B=y-1+3*f,L=_-1+3*f,J=v-1+3*f,st=h&255,j=u&255,dt=d&255,_t=this.perm[st+this.perm[j+this.perm[dt]]]%12,q=this.perm[st+R+this.perm[j+E+this.perm[dt+A]]]%12,at=this.perm[st+C+this.perm[j+S+this.perm[dt+M]]]%12,mt=this.perm[st+1+this.perm[j+1+this.perm[dt+1]]]%12,ct=.6-y*y-_*_-v*v;ct<0?i=0:(ct*=ct,i=ct*ct*this.dot3(this.grad3[_t],y,_,v));let yt=.6-D*D-V*V-F*F;yt<0?r=0:(yt*=yt,r=yt*yt*this.dot3(this.grad3[q],D,V,F));let Q=.6-K*K-$*$-U*U;Q<0?o=0:(Q*=Q,o=Q*Q*this.dot3(this.grad3[at],K,$,U));let St=.6-B*B-L*L-J*J;return St<0?a=0:(St*=St,a=St*St*this.dot3(this.grad3[mt],B,L,J)),32*(i+r+o+a)}noise4d(t,e,n,i){let r=this.grad4,o=this.simplex,a=this.perm,l=(Math.sqrt(5)-1)/4,c=(5-Math.sqrt(5))/20,h,u,d,f,m,x=(t+e+n+i)*l,g=Math.floor(t+x),p=Math.floor(e+x),y=Math.floor(n+x),_=Math.floor(i+x),v=(g+p+y+_)*c,R=g-v,E=p-v,A=y-v,C=_-v,S=t-R,M=e-E,D=n-A,V=i-C,F=S>M?32:0,K=S>D?16:0,$=M>D?8:0,U=S>V?4:0,B=M>V?2:0,L=D>V?1:0,J=F+K+$+U+B+L,st=o[J][0]>=3?1:0,j=o[J][1]>=3?1:0,dt=o[J][2]>=3?1:0,_t=o[J][3]>=3?1:0,q=o[J][0]>=2?1:0,at=o[J][1]>=2?1:0,mt=o[J][2]>=2?1:0,ct=o[J][3]>=2?1:0,yt=o[J][0]>=1?1:0,Q=o[J][1]>=1?1:0,St=o[J][2]>=1?1:0,ft=o[J][3]>=1?1:0,G=S-st+c,Y=M-j+c,P=D-dt+c,ht=V-_t+c,tt=S-q+2*c,ut=M-at+2*c,rt=D-mt+2*c,It=V-ct+2*c,Et=S-yt+3*c,I=M-Q+3*c,T=D-St+3*c,Z=V-ft+3*c,et=S-1+4*c,pt=M-1+4*c,lt=D-1+4*c,Nt=V-1+4*c,Rt=g&255,Lt=p&255,Kt=y&255,vt=_&255,Ot=a[Rt+a[Lt+a[Kt+a[vt]]]]%32,Jt=a[Rt+st+a[Lt+j+a[Kt+dt+a[vt+_t]]]]%32,jt=a[Rt+q+a[Lt+at+a[Kt+mt+a[vt+ct]]]]%32,Vt=a[Rt+yt+a[Lt+Q+a[Kt+St+a[vt+ft]]]]%32,he=a[Rt+1+a[Lt+1+a[Kt+1+a[vt+1]]]]%32,Qt=.6-S*S-M*M-D*D-V*V;Qt<0?h=0:(Qt*=Qt,h=Qt*Qt*this.dot4(r[Ot],S,M,D,V));let ue=.6-G*G-Y*Y-P*P-ht*ht;ue<0?u=0:(ue*=ue,u=ue*ue*this.dot4(r[Jt],G,Y,P,ht));let H=.6-tt*tt-ut*ut-rt*rt-It*It;H<0?d=0:(H*=H,d=H*H*this.dot4(r[jt],tt,ut,rt,It));let wt=.6-Et*Et-I*I-T*T-Z*Z;wt<0?f=0:(wt*=wt,f=wt*wt*this.dot4(r[Vt],Et,I,T,Z));let it=.6-et*et-pt*pt-lt*lt-Nt*Nt;return it<0?m=0:(it*=it,m=it*it*this.dot4(r[he],et,pt,lt,Nt)),27*(h+u+d+f+m)}};var Ya=class s extends An{constructor(t,e,n,i,r,o,a){super(),this.width=n!==void 0?n:512,this.height=i!==void 0?i:512,this.clear=!0,this.camera=e,this.scene=t,this.output=0,this._renderGBuffer=!0,this._visibilityCache=new Map,this.blendIntensity=1,this.pdRings=2,this.pdRadiusExponent=2,this.pdSamples=16,this.gtaoNoiseTexture=Lg(),this.pdNoiseTexture=this.generateNoise(),this.gtaoRenderTarget=new Ue(this.width,this.height,{type:fn}),this.pdRenderTarget=this.gtaoRenderTarget.clone(),this.gtaoMaterial=new Te({defines:Object.assign({},Ga.defines),uniforms:En.clone(Ga.uniforms),vertexShader:Ga.vertexShader,fragmentShader:Ga.fragmentShader,blending:Ke,depthTest:!1,depthWrite:!1}),this.gtaoMaterial.defines.PERSPECTIVE_CAMERA=this.camera.isPerspectiveCamera?1:0,this.gtaoMaterial.uniforms.tNoise.value=this.gtaoNoiseTexture,this.gtaoMaterial.uniforms.resolution.value.set(this.width,this.height),this.gtaoMaterial.uniforms.cameraNear.value=this.camera.near,this.gtaoMaterial.uniforms.cameraFar.value=this.camera.far,this.normalMaterial=new io,this.normalMaterial.blending=Ke,this.pdMaterial=new Te({defines:Object.assign({},Xa.defines),uniforms:En.clone(Xa.uniforms),vertexShader:Xa.vertexShader,fragmentShader:Xa.fragmentShader,depthTest:!1,depthWrite:!1}),this.pdMaterial.uniforms.tDiffuse.value=this.gtaoRenderTarget.texture,this.pdMaterial.uniforms.tNoise.value=this.pdNoiseTexture,this.pdMaterial.uniforms.resolution.value.set(this.width,this.height),this.pdMaterial.uniforms.lumaPhi.value=10,this.pdMaterial.uniforms.depthPhi.value=2,this.pdMaterial.uniforms.normalPhi.value=3,this.pdMaterial.uniforms.radius.value=8,this.depthRenderMaterial=new Te({defines:Object.assign({},Wa.defines),uniforms:En.clone(Wa.uniforms),vertexShader:Wa.vertexShader,fragmentShader:Wa.fragmentShader,blending:Ke}),this.depthRenderMaterial.uniforms.cameraNear.value=this.camera.near,this.depthRenderMaterial.uniforms.cameraFar.value=this.camera.far,this.copyMaterial=new Te({uniforms:En.clone(Rs.uniforms),vertexShader:Rs.vertexShader,fragmentShader:Rs.fragmentShader,transparent:!0,depthTest:!1,depthWrite:!1,blendSrc:Oa,blendDst:ji,blendEquation:xn,blendSrcAlpha:Na,blendDstAlpha:ji,blendEquationAlpha:xn}),this.blendMaterial=new Te({uniforms:En.clone(Zh.uniforms),vertexShader:Zh.vertexShader,fragmentShader:Zh.fragmentShader,transparent:!0,depthTest:!1,depthWrite:!1,blending:ao,blendSrc:Oa,blendDst:ji,blendEquation:xn,blendSrcAlpha:Na,blendDstAlpha:ji,blendEquationAlpha:xn}),this.fsQuad=new Ti(null),this.originalClearColor=new Mt,this.setGBuffer(r?r.depthTexture:void 0,r?r.normalTexture:void 0),o!==void 0&&this.updateGtaoMaterial(o),a!==void 0&&this.updatePdMaterial(a)}dispose(){this.gtaoNoiseTexture.dispose(),this.pdNoiseTexture.dispose(),this.normalRenderTarget.dispose(),this.gtaoRenderTarget.dispose(),this.pdRenderTarget.dispose(),this.normalMaterial.dispose(),this.pdMaterial.dispose(),this.copyMaterial.dispose(),this.depthRenderMaterial.dispose(),this.fsQuad.dispose()}get gtaoMap(){return this.pdRenderTarget.texture}setGBuffer(t,e){t!==void 0?(this.depthTexture=t,this.normalTexture=e,this._renderGBuffer=!1):(this.depthTexture=new ir,this.depthTexture.format=Xi,this.depthTexture.type=Wi,this.normalRenderTarget=new Ue(this.width,this.height,{minFilter:je,magFilter:je,type:fn,depthTexture:this.depthTexture}),this.normalTexture=this.normalRenderTarget.texture,this._renderGBuffer=!0);let n=this.normalTexture?1:0,i=this.depthTexture===this.normalTexture?"w":"x";this.gtaoMaterial.defines.NORMAL_VECTOR_TYPE=n,this.gtaoMaterial.defines.DEPTH_SWIZZLING=i,this.gtaoMaterial.uniforms.tNormal.value=this.normalTexture,this.gtaoMaterial.uniforms.tDepth.value=this.depthTexture,this.pdMaterial.defines.NORMAL_VECTOR_TYPE=n,this.pdMaterial.defines.DEPTH_SWIZZLING=i,this.pdMaterial.uniforms.tNormal.value=this.normalTexture,this.pdMaterial.uniforms.tDepth.value=this.depthTexture,this.depthRenderMaterial.uniforms.tDepth.value=this.normalRenderTarget.depthTexture}setSceneClipBox(t){t?(this.gtaoMaterial.needsUpdate=this.gtaoMaterial.defines.SCENE_CLIP_BOX!==1,this.gtaoMaterial.defines.SCENE_CLIP_BOX=1,this.gtaoMaterial.uniforms.sceneBoxMin.value.copy(t.min),this.gtaoMaterial.uniforms.sceneBoxMax.value.copy(t.max)):(this.gtaoMaterial.needsUpdate=this.gtaoMaterial.defines.SCENE_CLIP_BOX===0,this.gtaoMaterial.defines.SCENE_CLIP_BOX=0)}updateGtaoMaterial(t){t.radius!==void 0&&(this.gtaoMaterial.uniforms.radius.value=t.radius),t.distanceExponent!==void 0&&(this.gtaoMaterial.uniforms.distanceExponent.value=t.distanceExponent),t.thickness!==void 0&&(this.gtaoMaterial.uniforms.thickness.value=t.thickness),t.distanceFallOff!==void 0&&(this.gtaoMaterial.uniforms.distanceFallOff.value=t.distanceFallOff,this.gtaoMaterial.needsUpdate=!0),t.scale!==void 0&&(this.gtaoMaterial.uniforms.scale.value=t.scale),t.samples!==void 0&&t.samples!==this.gtaoMaterial.defines.SAMPLES&&(this.gtaoMaterial.defines.SAMPLES=t.samples,this.gtaoMaterial.needsUpdate=!0),t.screenSpaceRadius!==void 0&&(t.screenSpaceRadius?1:0)!==this.gtaoMaterial.defines.SCREEN_SPACE_RADIUS&&(this.gtaoMaterial.defines.SCREEN_SPACE_RADIUS=t.screenSpaceRadius?1:0,this.gtaoMaterial.needsUpdate=!0)}updatePdMaterial(t){let e=!1;t.lumaPhi!==void 0&&(this.pdMaterial.uniforms.lumaPhi.value=t.lumaPhi),t.depthPhi!==void 0&&(this.pdMaterial.uniforms.depthPhi.value=t.depthPhi),t.normalPhi!==void 0&&(this.pdMaterial.uniforms.normalPhi.value=t.normalPhi),t.radius!==void 0&&t.radius!==this.radius&&(this.pdMaterial.uniforms.radius.value=t.radius),t.radiusExponent!==void 0&&t.radiusExponent!==this.pdRadiusExponent&&(this.pdRadiusExponent=t.radiusExponent,e=!0),t.rings!==void 0&&t.rings!==this.pdRings&&(this.pdRings=t.rings,e=!0),t.samples!==void 0&&t.samples!==this.pdSamples&&(this.pdSamples=t.samples,e=!0),e&&(this.pdMaterial.defines.SAMPLES=this.pdSamples,this.pdMaterial.defines.SAMPLE_VECTORS=Jf(this.pdSamples,this.pdRings,this.pdRadiusExponent),this.pdMaterial.needsUpdate=!0)}render(t,e,n){switch(this._renderGBuffer&&(this.overrideVisibility(),this.renderOverride(t,this.normalMaterial,this.normalRenderTarget,7829503,1),this.restoreVisibility()),this.gtaoMaterial.uniforms.cameraNear.value=this.camera.near,this.gtaoMaterial.uniforms.cameraFar.value=this.camera.far,this.gtaoMaterial.uniforms.cameraProjectionMatrix.value.copy(this.camera.projectionMatrix),this.gtaoMaterial.uniforms.cameraProjectionMatrixInverse.value.copy(this.camera.projectionMatrixInverse),this.gtaoMaterial.uniforms.cameraWorldMatrix.value.copy(this.camera.matrixWorld),this.renderPass(t,this.gtaoMaterial,this.gtaoRenderTarget,16777215,1),this.pdMaterial.uniforms.cameraProjectionMatrixInverse.value.copy(this.camera.projectionMatrixInverse),this.renderPass(t,this.pdMaterial,this.pdRenderTarget,16777215,1),this.output){case s.OUTPUT.Off:break;case s.OUTPUT.Diffuse:this.copyMaterial.uniforms.tDiffuse.value=n.texture,this.copyMaterial.blending=Ke,this.renderPass(t,this.copyMaterial,this.renderToScreen?null:e);break;case s.OUTPUT.AO:this.copyMaterial.uniforms.tDiffuse.value=this.gtaoRenderTarget.texture,this.copyMaterial.blending=Ke,this.renderPass(t,this.copyMaterial,this.renderToScreen?null:e);break;case s.OUTPUT.Denoise:this.copyMaterial.uniforms.tDiffuse.value=this.pdRenderTarget.texture,this.copyMaterial.blending=Ke,this.renderPass(t,this.copyMaterial,this.renderToScreen?null:e);break;case s.OUTPUT.Depth:this.depthRenderMaterial.uniforms.cameraNear.value=this.camera.near,this.depthRenderMaterial.uniforms.cameraFar.value=this.camera.far,this.renderPass(t,this.depthRenderMaterial,this.renderToScreen?null:e);break;case s.OUTPUT.Normal:this.copyMaterial.uniforms.tDiffuse.value=this.normalRenderTarget.texture,this.copyMaterial.blending=Ke,this.renderPass(t,this.copyMaterial,this.renderToScreen?null:e);break;case s.OUTPUT.Default:this.copyMaterial.uniforms.tDiffuse.value=n.texture,this.copyMaterial.blending=Ke,this.renderPass(t,this.copyMaterial,this.renderToScreen?null:e),this.blendMaterial.uniforms.intensity.value=this.blendIntensity,this.blendMaterial.uniforms.tDiffuse.value=this.pdRenderTarget.texture,this.renderPass(t,this.blendMaterial,this.renderToScreen?null:e);break;default:console.warn("THREE.GTAOPass: Unknown output type.")}}renderPass(t,e,n,i,r){t.getClearColor(this.originalClearColor);let o=t.getClearAlpha(),a=t.autoClear;t.setRenderTarget(n),t.autoClear=!1,i!=null&&(t.setClearColor(i),t.setClearAlpha(r||0),t.clear()),this.fsQuad.material=e,this.fsQuad.render(t),t.autoClear=a,t.setClearColor(this.originalClearColor),t.setClearAlpha(o)}renderOverride(t,e,n,i,r){t.getClearColor(this.originalClearColor);let o=t.getClearAlpha(),a=t.autoClear;t.setRenderTarget(n),t.autoClear=!1,i=e.clearColor||i,r=e.clearAlpha||r,i!=null&&(t.setClearColor(i),t.setClearAlpha(r||0),t.clear()),this.scene.overrideMaterial=e,t.render(this.scene,this.camera),this.scene.overrideMaterial=null,t.autoClear=a,t.setClearColor(this.originalClearColor),t.setClearAlpha(o)}setSize(t,e){this.width=t,this.height=e,this.gtaoRenderTarget.setSize(t,e),this.normalRenderTarget.setSize(t,e),this.pdRenderTarget.setSize(t,e),this.gtaoMaterial.uniforms.resolution.value.set(t,e),this.gtaoMaterial.uniforms.cameraProjectionMatrix.value.copy(this.camera.projectionMatrix),this.gtaoMaterial.uniforms.cameraProjectionMatrixInverse.value.copy(this.camera.projectionMatrixInverse),this.pdMaterial.uniforms.resolution.value.set(t,e),this.pdMaterial.uniforms.cameraProjectionMatrixInverse.value.copy(this.camera.projectionMatrixInverse)}overrideVisibility(){let t=this.scene,e=this._visibilityCache;t.traverse(function(n){e.set(n,n.visible),(n.isPoints||n.isLine)&&(n.visible=!1)})}restoreVisibility(){let t=this.scene,e=this._visibilityCache;t.traverse(function(n){let i=e.get(n);n.visible=i}),e.clear()}generateNoise(t=64){let e=new Jh,n=t*t*4,i=new Uint8Array(n);for(let o=0;o<t;o++)for(let a=0;a<t;a++){let l=o,c=a;i[(o*t+a)*4]=(e.noise(l,c)*.5+.5)*255,i[(o*t+a)*4+1]=(e.noise(l+t,c)*.5+.5)*255,i[(o*t+a)*4+2]=(e.noise(l,c+t)*.5+.5)*255,i[(o*t+a)*4+3]=(e.noise(l+t,c+t)*.5+.5)*255}let r=new vn(i,t,t,cn,Zn);return r.wrapS=Sn,r.wrapT=Sn,r.needsUpdate=!0,r}};Ya.OUTPUT={Off:-1,Default:0,Diffuse:1,Depth:2,Normal:3,AO:4,Denoise:5};var Ug={name:"LuminosityHighPassShader",shaderID:"luminosityHighPass",uniforms:{tDiffuse:{value:null},luminosityThreshold:{value:1},smoothWidth:{value:1},defaultColor:{value:new Mt(0)},defaultOpacity:{value:0}},vertexShader:`

		varying vec2 vUv;

		void main() {

			vUv = uv;

			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );

		}`,fragmentShader:`

		uniform sampler2D tDiffuse;
		uniform vec3 defaultColor;
		uniform float defaultOpacity;
		uniform float luminosityThreshold;
		uniform float smoothWidth;

		varying vec2 vUv;

		void main() {

			vec4 texel = texture2D( tDiffuse, vUv );

			float v = luminance( texel.xyz );

			vec4 outputColor = vec4( defaultColor.rgb, defaultOpacity );

			float alpha = smoothstep( luminosityThreshold, luminosityThreshold + smoothWidth, v );

			gl_FragColor = mix( outputColor, texel, alpha );

		}`};var So=class s extends An{constructor(t,e,n,i){super(),this.strength=e!==void 0?e:1,this.radius=n,this.threshold=i,this.resolution=t!==void 0?new nt(t.x,t.y):new nt(256,256),this.clearColor=new Mt(0,0,0),this.renderTargetsHorizontal=[],this.renderTargetsVertical=[],this.nMips=5;let r=Math.round(this.resolution.x/2),o=Math.round(this.resolution.y/2);this.renderTargetBright=new Ue(r,o,{type:fn}),this.renderTargetBright.texture.name="UnrealBloomPass.bright",this.renderTargetBright.texture.generateMipmaps=!1;for(let u=0;u<this.nMips;u++){let d=new Ue(r,o,{type:fn});d.texture.name="UnrealBloomPass.h"+u,d.texture.generateMipmaps=!1,this.renderTargetsHorizontal.push(d);let f=new Ue(r,o,{type:fn});f.texture.name="UnrealBloomPass.v"+u,f.texture.generateMipmaps=!1,this.renderTargetsVertical.push(f),r=Math.round(r/2),o=Math.round(o/2)}let a=Ug;this.highPassUniforms=En.clone(a.uniforms),this.highPassUniforms.luminosityThreshold.value=i,this.highPassUniforms.smoothWidth.value=.01,this.materialHighPassFilter=new Te({uniforms:this.highPassUniforms,vertexShader:a.vertexShader,fragmentShader:a.fragmentShader}),this.separableBlurMaterials=[];let l=[3,5,7,9,11];r=Math.round(this.resolution.x/2),o=Math.round(this.resolution.y/2);for(let u=0;u<this.nMips;u++)this.separableBlurMaterials.push(this.getSeperableBlurMaterial(l[u])),this.separableBlurMaterials[u].uniforms.invSize.value=new nt(1/r,1/o),r=Math.round(r/2),o=Math.round(o/2);this.compositeMaterial=this.getCompositeMaterial(this.nMips),this.compositeMaterial.uniforms.blurTexture1.value=this.renderTargetsVertical[0].texture,this.compositeMaterial.uniforms.blurTexture2.value=this.renderTargetsVertical[1].texture,this.compositeMaterial.uniforms.blurTexture3.value=this.renderTargetsVertical[2].texture,this.compositeMaterial.uniforms.blurTexture4.value=this.renderTargetsVertical[3].texture,this.compositeMaterial.uniforms.blurTexture5.value=this.renderTargetsVertical[4].texture,this.compositeMaterial.uniforms.bloomStrength.value=e,this.compositeMaterial.uniforms.bloomRadius.value=.1;let c=[1,.8,.6,.4,.2];this.compositeMaterial.uniforms.bloomFactors.value=c,this.bloomTintColors=[new w(1,1,1),new w(1,1,1),new w(1,1,1),new w(1,1,1),new w(1,1,1)],this.compositeMaterial.uniforms.bloomTintColors.value=this.bloomTintColors;let h=Rs;this.copyUniforms=En.clone(h.uniforms),this.blendMaterial=new Te({uniforms:this.copyUniforms,vertexShader:h.vertexShader,fragmentShader:h.fragmentShader,blending:ta,depthTest:!1,depthWrite:!1,transparent:!0}),this.enabled=!0,this.needsSwap=!1,this._oldClearColor=new Mt,this.oldClearAlpha=1,this.basic=new de,this.fsQuad=new Ti(null)}dispose(){for(let t=0;t<this.renderTargetsHorizontal.length;t++)this.renderTargetsHorizontal[t].dispose();for(let t=0;t<this.renderTargetsVertical.length;t++)this.renderTargetsVertical[t].dispose();this.renderTargetBright.dispose();for(let t=0;t<this.separableBlurMaterials.length;t++)this.separableBlurMaterials[t].dispose();this.compositeMaterial.dispose(),this.blendMaterial.dispose(),this.basic.dispose(),this.fsQuad.dispose()}setSize(t,e){let n=Math.round(t/2),i=Math.round(e/2);this.renderTargetBright.setSize(n,i);for(let r=0;r<this.nMips;r++)this.renderTargetsHorizontal[r].setSize(n,i),this.renderTargetsVertical[r].setSize(n,i),this.separableBlurMaterials[r].uniforms.invSize.value=new nt(1/n,1/i),n=Math.round(n/2),i=Math.round(i/2)}render(t,e,n,i,r){t.getClearColor(this._oldClearColor),this.oldClearAlpha=t.getClearAlpha();let o=t.autoClear;t.autoClear=!1,t.setClearColor(this.clearColor,0),r&&t.state.buffers.stencil.setTest(!1),this.renderToScreen&&(this.fsQuad.material=this.basic,this.basic.map=n.texture,t.setRenderTarget(null),t.clear(),this.fsQuad.render(t)),this.highPassUniforms.tDiffuse.value=n.texture,this.highPassUniforms.luminosityThreshold.value=this.threshold,this.fsQuad.material=this.materialHighPassFilter,t.setRenderTarget(this.renderTargetBright),t.clear(),this.fsQuad.render(t);let a=this.renderTargetBright;for(let l=0;l<this.nMips;l++)this.fsQuad.material=this.separableBlurMaterials[l],this.separableBlurMaterials[l].uniforms.colorTexture.value=a.texture,this.separableBlurMaterials[l].uniforms.direction.value=s.BlurDirectionX,t.setRenderTarget(this.renderTargetsHorizontal[l]),t.clear(),this.fsQuad.render(t),this.separableBlurMaterials[l].uniforms.colorTexture.value=this.renderTargetsHorizontal[l].texture,this.separableBlurMaterials[l].uniforms.direction.value=s.BlurDirectionY,t.setRenderTarget(this.renderTargetsVertical[l]),t.clear(),this.fsQuad.render(t),a=this.renderTargetsVertical[l];this.fsQuad.material=this.compositeMaterial,this.compositeMaterial.uniforms.bloomStrength.value=this.strength,this.compositeMaterial.uniforms.bloomRadius.value=this.radius,this.compositeMaterial.uniforms.bloomTintColors.value=this.bloomTintColors,t.setRenderTarget(this.renderTargetsHorizontal[0]),t.clear(),this.fsQuad.render(t),this.fsQuad.material=this.blendMaterial,this.copyUniforms.tDiffuse.value=this.renderTargetsHorizontal[0].texture,r&&t.state.buffers.stencil.setTest(!0),this.renderToScreen?(t.setRenderTarget(null),this.fsQuad.render(t)):(t.setRenderTarget(n),this.fsQuad.render(t)),t.setClearColor(this._oldClearColor,this.oldClearAlpha),t.autoClear=o}getSeperableBlurMaterial(t){let e=[];for(let n=0;n<t;n++)e.push(.39894*Math.exp(-.5*n*n/(t*t))/t);return new Te({defines:{KERNEL_RADIUS:t},uniforms:{colorTexture:{value:null},invSize:{value:new nt(.5,.5)},direction:{value:new nt(.5,.5)},gaussianCoefficients:{value:e}},vertexShader:`varying vec2 vUv;
				void main() {
					vUv = uv;
					gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
				}`,fragmentShader:`#include <common>
				varying vec2 vUv;
				uniform sampler2D colorTexture;
				uniform vec2 invSize;
				uniform vec2 direction;
				uniform float gaussianCoefficients[KERNEL_RADIUS];

				void main() {
					float weightSum = gaussianCoefficients[0];
					vec3 diffuseSum = texture2D( colorTexture, vUv ).rgb * weightSum;
					for( int i = 1; i < KERNEL_RADIUS; i ++ ) {
						float x = float(i);
						float w = gaussianCoefficients[i];
						vec2 uvOffset = direction * invSize * x;
						vec3 sample1 = texture2D( colorTexture, vUv + uvOffset ).rgb;
						vec3 sample2 = texture2D( colorTexture, vUv - uvOffset ).rgb;
						diffuseSum += (sample1 + sample2) * w;
						weightSum += 2.0 * w;
					}
					gl_FragColor = vec4(diffuseSum/weightSum, 1.0);
				}`})}getCompositeMaterial(t){return new Te({defines:{NUM_MIPS:t},uniforms:{blurTexture1:{value:null},blurTexture2:{value:null},blurTexture3:{value:null},blurTexture4:{value:null},blurTexture5:{value:null},bloomStrength:{value:1},bloomFactors:{value:null},bloomTintColors:{value:null},bloomRadius:{value:0}},vertexShader:`varying vec2 vUv;
				void main() {
					vUv = uv;
					gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
				}`,fragmentShader:`varying vec2 vUv;
				uniform sampler2D blurTexture1;
				uniform sampler2D blurTexture2;
				uniform sampler2D blurTexture3;
				uniform sampler2D blurTexture4;
				uniform sampler2D blurTexture5;
				uniform float bloomStrength;
				uniform float bloomRadius;
				uniform float bloomFactors[NUM_MIPS];
				uniform vec3 bloomTintColors[NUM_MIPS];

				float lerpBloomFactor(const in float factor) {
					float mirrorFactor = 1.2 - factor;
					return mix(factor, mirrorFactor, bloomRadius);
				}

				void main() {
					gl_FragColor = bloomStrength * ( lerpBloomFactor(bloomFactors[0]) * vec4(bloomTintColors[0], 1.0) * texture2D(blurTexture1, vUv) +
						lerpBloomFactor(bloomFactors[1]) * vec4(bloomTintColors[1], 1.0) * texture2D(blurTexture2, vUv) +
						lerpBloomFactor(bloomFactors[2]) * vec4(bloomTintColors[2], 1.0) * texture2D(blurTexture3, vUv) +
						lerpBloomFactor(bloomFactors[3]) * vec4(bloomTintColors[3], 1.0) * texture2D(blurTexture4, vUv) +
						lerpBloomFactor(bloomFactors[4]) * vec4(bloomTintColors[4], 1.0) * texture2D(blurTexture5, vUv) );
				}`})}};So.BlurDirectionX=new nt(1,0);So.BlurDirectionY=new nt(0,1);var Kh={uniforms:{tDiffuse:{value:null},dir:{value:new nt(1,0)},res:{value:new nt(1,1)},focus:{value:.5},band:{value:.16},falloff:{value:.35},amount:{value:6}},vertexShader:"varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }",fragmentShader:`
    uniform sampler2D tDiffuse; uniform vec2 dir; uniform vec2 res; uniform float focus, band, falloff, amount;
    varying vec2 vUv;
    void main(){
      float d = abs(vUv.y - focus);
      float k = smoothstep(band, band + falloff, d);
      vec2 step = dir / res * amount * k;
      vec4 acc = texture2D(tDiffuse, vUv) * 0.2270270270;
      acc += texture2D(tDiffuse, vUv + step * 1.3846153846) * 0.3162162162;
      acc += texture2D(tDiffuse, vUv - step * 1.3846153846) * 0.3162162162;
      acc += texture2D(tDiffuse, vUv + step * 3.2307692308) * 0.0702702703;
      acc += texture2D(tDiffuse, vUv - step * 3.2307692308) * 0.0702702703;
      gl_FragColor = acc;
    }`},_S={uniforms:{tDiffuse:{value:null},time:{value:0},amount:{value:.035},vig:{value:0},res:{value:new nt(1,1)},bg0:{value:new w(1,1,1)},bg1:{value:new w(1,1,1)},bg2:{value:new w(1,1,1)},dotCol:{value:new me(0,0,0,0)},dotStep:{value:28},center:{value:new nt(.5,.52)},edgeFade:{value:0}},vertexShader:"varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }",fragmentShader:`
    uniform sampler2D tDiffuse; uniform float time, amount, vig, dotStep, edgeFade; uniform vec2 res, center;
    uniform vec3 bg0, bg1, bg2; uniform vec4 dotCol; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233))) * 43758.5453); }
    void main(){
      vec4 c = texture2D(tDiffuse, vUv);
      float a = clamp(c.a, 0.0, 1.0);
      vec2 q = (vUv - center) * vec2(res.x / res.y, 1.0);
      float r = length(q) / 1.1;
      vec3 bg = r < 0.5 ? mix(bg0, bg1, r / 0.5) : mix(bg1, bg2, clamp((r - 0.5) / 0.5, 0.0, 1.0));
      vec2 g = mod(gl_FragCoord.xy, dotStep) - dotStep * 0.5;
      float dd = 1.0 - smoothstep(dotStep * 0.05, dotStep * 0.05 + 1.0, length(g));
      float ef = smoothstep(0.0, 0.12, vUv.x) * smoothstep(0.0, 0.12, 1.0 - vUv.x) * smoothstep(0.0, 0.25, vUv.y) * smoothstep(0.0, 0.25, 1.0 - vUv.y);
      bg = mix(bg, dotCol.rgb, dotCol.a * dd * mix(1.0, ef, edgeFade));
      vec2 px = floor(vUv * res);
      float n = h(px + fract(time) * 91.7) - 0.5;
      vec3 col = c.rgb + n * amount * a + bg * (1.0 - a);
      vec2 v = vUv - 0.5;
      col *= 1.0 - vig * dot(v, v) * 1.6;
      gl_FragColor = vec4(col, 1.0);
    }`};function Ng(s,t,e,n,i,r={}){let o=new Ue(n,i,{type:fn,samples:r.samples??4}),a=new Yh(s,o);a.setPixelRatio(s.getPixelRatio()),a.setSize(n,i),a.addPass(new bo(t,e));let l=null;if(r.ao!==!1){l=new Ya(t,e,n,i),l.overrideVisibility=function(){let y=this._visibilityCache;this._bg=this.scene.background,this.scene.background=null,this.scene.traverse(_=>{y.set(_,_.visible),(_.isPoints||_.isLine||_.isSprite||_.userData.noAO)&&(_.visible=!1)})};let p=l.restoreVisibility.bind(l);l.restoreVisibility=function(){p(),this._bg!==void 0&&(this.scene.background=this._bg,this._bg=void 0)},l.updateGtaoMaterial({radius:.6,distanceExponent:1.4,thickness:1.2,scale:1,samples:16}),l.updatePdMaterial({lumaPhi:10,depthPhi:2,normalPhi:3,radius:6,rings:2,samples:16}),l.blendIntensity=r.aoIntensity??.9,a.addPass(l)}let c=null;r.bloom!==!1&&(c=new So(new nt(n,i),.35,.4,1.4),Object.assign(c.blendMaterial,{blending:ao,blendEquation:xn,blendSrc:Yr,blendDst:Ua,blendEquationAlpha:xn,blendSrcAlpha:ji,blendDstAlpha:Ua}),a.addPass(c));let h=new wi(Kh);h.uniforms.dir.value.set(1,0);let u=new wi(Kh);u.uniforms.dir.value.set(0,1);let d=new wi(Kh);d.uniforms.dir.value.set(1,0);let f=new wi(Kh);f.uniforms.dir.value.set(0,1);let m=[h,u,d,f];if(r.tilt!==!1&&m.forEach(p=>a.addPass(p)),a.addPass(new qh),r.overlay){let p=new bo(r.overlay,e);p.clear=!1,p.clearDepth=!0,a.addPass(p)}if(r.ui){let p=new bo(r.ui.scene,r.ui.camera);p.clear=!1,p.clearDepth=!0,a.addPass(p)}let x=new wi(_S);a.addPass(x);let g={composer:a,gtao:l,bloom:c,tilt:m,grain:x,setTilt({focus:p=.5,band:y=.16,falloff:_=.35,amount:v=5}={}){m.forEach((R,E)=>{R.uniforms.focus.value=p,R.uniforms.band.value=y,R.uniforms.falloff.value=_,R.uniforms.amount.value=E<2?v:v*.5})},setSize(p,y){a.setSize(p,y);let _=s.getPixelRatio();m.forEach(v=>v.uniforms.res.value.set(p*_,y*_)),x.uniforms.res.value.set(p*_,y*_)},render(p){x.uniforms.time.value=p,a.render()},setBackground({bg:p,dot:y,vig:_=0,edgeFade:v=0}){x.uniforms.edgeFade.value=v;let R=E=>{let A=parseInt(E.slice(1),16);return new w((A>>16&255)/255,(A>>8&255)/255,(A&255)/255)};x.uniforms.bg0.value.copy(R(p[0])),x.uniforms.bg1.value.copy(R(p[1])),x.uniforms.bg2.value.copy(R(p[2])),x.uniforms.dotCol.value.set(...y),x.uniforms.vig.value=_,x.uniforms.dotStep.value=28*s.getPixelRatio()}};return g.setSize(n,i),g.setTilt(),g}var Ai={h:0,s:0,l:0};function yS(s){let t=s.image;if(!t||!t.getContext)return null;let e=16,n=document.createElement("canvas");n.width=e,n.height=e;let i=n.getContext("2d");i.drawImage(t,0,0,e,e);let r=i.getImageData(0,0,e,e).data,o=0,a=0,l=0;for(let h=0;h<r.length;h+=4)o+=r[h],a+=r[h+1],l+=r[h+2];let c=255*e*e;return new Mt().setRGB(o/c,a/c,l/c,ke)}function Og(s,{sat:t=.6,lift:e=.08}={}){s.getHSL(Ai,ke);let n=Ai.h*360;return!(n>160&&n<200)&&Ai.s>.06&&(Ai.s*=t),Ai.l=Ai.l+(1-Ai.l)*e,s.setHSL(Ai.h,Ai.s,Ai.l,ke),s}var jh={lawn:"#b3c4b5",gallop:"#d3c7b0",gravel:"#efe8da"};function Fg(s,t={}){let e=new Set;s.traverse(n=>{n.userData.horse&&n.traverse(i=>{if(i.isMesh)for(let r of Array.isArray(i.material)?i.material:[i.material])!r||e.has(r)||!r.isMeshStandardMaterial||r.map||(e.add(r),Og(r.color,{sat:.42,lift:.04}),r.metalness=0,r.roughness=Math.max(r.roughness,.78),r.needsUpdate=!0)})}),s.traverse(n=>{if(!n.isMesh||n.userData.shadowPlane)return;let i=Array.isArray(n.material)?n.material:[n.material];for(let r of i)if(!(!r||e.has(r)||!r.isMeshStandardMaterial||r.toneMapped===!1)){if(e.add(r),r.map&&r.map.userData&&r.map.userData.world){let o=yS(r.map);o&&r.color.multiply(o),r.map=null}r.map||(r.vertexColors||Og(r.color,t),r.metalness=0,r.roughness=Math.max(r.roughness,.78),r.envMapIntensity=.8,r.needsUpdate=!0)}})}function qa(s,t=!1){let e=s[0].index!==null,n=new Set(Object.keys(s[0].attributes)),i=new Set(Object.keys(s[0].morphAttributes)),r={},o={},a=s[0].morphTargetsRelative,l=new $t,c=0;for(let h=0;h<s.length;++h){let u=s[h],d=0;if(e!==(u.index!==null))return console.error("THREE.BufferGeometryUtils: .mergeGeometries() failed with geometry at index "+h+". All geometries must have compatible attributes; make sure index attribute exists among all geometries, or in none of them."),null;for(let f in u.attributes){if(!n.has(f))return console.error("THREE.BufferGeometryUtils: .mergeGeometries() failed with geometry at index "+h+'. All geometries must have compatible attributes; make sure "'+f+'" attribute exists among all geometries, or in none of them.'),null;r[f]===void 0&&(r[f]=[]),r[f].push(u.attributes[f]),d++}if(d!==n.size)return console.error("THREE.BufferGeometryUtils: .mergeGeometries() failed with geometry at index "+h+". Make sure all geometries have the same number of attributes."),null;if(a!==u.morphTargetsRelative)return console.error("THREE.BufferGeometryUtils: .mergeGeometries() failed with geometry at index "+h+". .morphTargetsRelative must be consistent throughout all geometries."),null;for(let f in u.morphAttributes){if(!i.has(f))return console.error("THREE.BufferGeometryUtils: .mergeGeometries() failed with geometry at index "+h+".  .morphAttributes must be consistent throughout all geometries."),null;o[f]===void 0&&(o[f]=[]),o[f].push(u.morphAttributes[f])}if(t){let f;if(e)f=u.index.count;else if(u.attributes.position!==void 0)f=u.attributes.position.count;else return console.error("THREE.BufferGeometryUtils: .mergeGeometries() failed with geometry at index "+h+". The geometry must have either an index or a position attribute"),null;l.addGroup(c,f,h),c+=f}}if(e){let h=0,u=[];for(let d=0;d<s.length;++d){let f=s[d].index;for(let m=0;m<f.count;++m)u.push(f.getX(m)+h);h+=s[d].attributes.position.count}l.setIndex(u)}for(let h in r){let u=Bg(r[h]);if(!u)return console.error("THREE.BufferGeometryUtils: .mergeGeometries() failed while trying to merge the "+h+" attribute."),null;l.setAttribute(h,u)}for(let h in o){let u=o[h][0].length;if(u===0)break;l.morphAttributes=l.morphAttributes||{},l.morphAttributes[h]=[];for(let d=0;d<u;++d){let f=[];for(let x=0;x<o[h].length;++x)f.push(o[h][x][d]);let m=Bg(f);if(!m)return console.error("THREE.BufferGeometryUtils: .mergeGeometries() failed while trying to merge the "+h+" morphAttribute."),null;l.morphAttributes[h].push(m)}}return l}function Bg(s){let t,e,n,i=-1,r=0;for(let c=0;c<s.length;++c){let h=s[c];if(t===void 0&&(t=h.array.constructor),t!==h.array.constructor)return console.error("THREE.BufferGeometryUtils: .mergeAttributes() failed. BufferAttribute.array must be of consistent array types across matching attributes."),null;if(e===void 0&&(e=h.itemSize),e!==h.itemSize)return console.error("THREE.BufferGeometryUtils: .mergeAttributes() failed. BufferAttribute.itemSize must be consistent across matching attributes."),null;if(n===void 0&&(n=h.normalized),n!==h.normalized)return console.error("THREE.BufferGeometryUtils: .mergeAttributes() failed. BufferAttribute.normalized must be consistent across matching attributes."),null;if(i===-1&&(i=h.gpuType),i!==h.gpuType)return console.error("THREE.BufferGeometryUtils: .mergeAttributes() failed. BufferAttribute.gpuType must be consistent across matching attributes."),null;r+=h.count*e}let o=new t(r),a=new pe(o,e,n),l=0;for(let c=0;c<s.length;++c){let h=s[c];if(h.isInterleavedBufferAttribute){let u=l/e;for(let d=0,f=h.count;d<f;d++)for(let m=0;m<e;m++){let x=h.getComponent(d,m);a.setComponent(d+u,m,x)}}else o.set(h.array,l);l+=h.count*e}return i!==void 0&&(a.gpuType=i),a}function zg(s){s.updateMatrixWorld(!0);let t=new Xt().copy(s.matrixWorld).invert(),e=new Map,n=[],i=a=>{if(!a.userData.dynamic){if(a.isMesh&&!a.isInstancedMesh&&!Array.isArray(a.material)&&a.visible&&a.geometry.attributes.position){let l=a.material.uuid+(a.castShadow?"c":"")+(a.receiveShadow?"r":"")+(a.userData.noAO?"n":"");e.has(l)||e.set(l,{mat:a.material,cast:a.castShadow,receive:a.receiveShadow,noAO:!!a.userData.noAO,geos:[]});let c=a.geometry.index?a.geometry.toNonIndexed():a.geometry.clone();for(let h of Object.keys(c.attributes))["position","normal","uv","color"].includes(h)||c.deleteAttribute(h);c.attributes.uv||c.setAttribute("uv",new pe(new Float32Array(c.attributes.position.count*2),2)),c.attributes.normal||c.computeVertexNormals(),c.applyMatrix4(new Xt().multiplyMatrices(t,a.matrixWorld)),e.get(l).geos.push(c),n.push(a)}for(let l of a.children)i(l)}};i(s);let r=n.length,o=0;for(let{mat:a,cast:l,receive:c,noAO:h,geos:u}of e.values()){let d=new Map;for(let f of u){let m=Object.keys(f.attributes).sort().join(",");d.has(m)||d.set(m,[]),d.get(m).push(f)}for(let f of d.values()){let m=f.length===1?f[0]:qa(f,!1);if(!m)continue;m.computeBoundingSphere();let x=new zt(m,a);x.castShadow=l,x.receiveShadow=c,x.userData.noAO=h,x.name="baked",s.add(x),o++}}for(let a of n)a.parent&&a.parent.remove(a);return{before:r,after:o}}function kg(s){let t=0,e=0,n=i=>{let r=i.children.filter(a=>a.isMesh&&!a.isInstancedMesh&&!Array.isArray(a.material)&&a.children.length===0&&a.visible),o=new Map;for(let a of r){let l=a.material.uuid+(a.castShadow?"c":"")+(a.receiveShadow?"r":"");o.has(l)||o.set(l,[]),o.get(l).push(a)}for(let a of o.values()){if(a.length<2)continue;let l=a.map(u=>{u.updateMatrix();let d=u.geometry.index?u.geometry.toNonIndexed():u.geometry.clone();for(let f of Object.keys(d.attributes))["position","normal","uv"].includes(f)||d.deleteAttribute(f);return d.attributes.uv||d.setAttribute("uv",new pe(new Float32Array(d.attributes.position.count*2),2)),d.applyMatrix4(u.matrix),d}),c=qa(l,!1);if(!c)continue;c.computeBoundingSphere();let h=new zt(c,a[0].material);h.castShadow=a[0].castShadow,h.receiveShadow=a[0].receiveShadow,t+=a.length,e++,a.forEach(u=>i.remove(u)),i.add(h)}for(let a of[...i.children])a.isMesh||n(a)};return n(s),{before:t,after:e}}var Eo={teal:Pt.teal,green:Pt.teal2,mint:Pt.sage,lime:Pt.gold,cream:Pt.ivory,ink:Pt.charcoal},Hg={focus:.5,band:.13,falloff:.3,amount:6},Kf={yard:[0,0,0],gallops:[0,-1.6,25.5],office:[39,1.2,20.9],billing:[31.9,-.6,49.7],supplier:[62,1,26]},Za={hero:{pos:[-61.7,100.1,138.6],target:[14.7,-1,22.3],fov:20,tilt:{focus:.5,band:.36,falloff:.35,amount:1.4}},office:{pos:[23.5,18.5,42.9],target:[39.5,1.2,20.9],fov:32,tilt:{focus:.5,band:.16,falloff:.32,amount:4}},billing:{pos:[14.2,20,75.5],target:[32.3,1.4,49.9],fov:32,tilt:{focus:.5,band:.18,falloff:.32,amount:3.5}},yard:{pos:[-25,21,29],target:[-1.5,0,1],fov:30,tilt:{focus:.5,band:.15,falloff:.32,amount:5}},walker:{pos:[-19.5,8.5,20],target:[-8.8,.8,6.8],fov:32,tilt:Hg},gallops:{pos:[-21,8,48],target:[1,-1,25],fov:32,tilt:Hg},stables:{pos:[-9.5,6.5,9.5],target:[0,1,-2.6],fov:34,tilt:{focus:.42,band:.16,falloff:.3,amount:6}}};function Vg(s,t={}){let e=$i[t.theme]?t.theme==="light"?"white":t.theme:"white",n=$i[e],i=Math.min(window.devicePixelRatio||1,t.maxPixelRatio??2),r=i,o=new pa({canvas:s,antialias:!1,powerPreference:"high-performance",preserveDrawingBuffer:t.preserve!==!1});o.setPixelRatio(i);let a=()=>[Math.max(2,s.clientWidth),Math.max(2,s.clientHeight)],[l,c]=a();o.setSize(l,c,!1),o.shadowMap.enabled=!0,o.shadowMap.type=vh,o.toneMapping=lo,o.toneMappingExposure=.95;let h=new vi;h.background=null,o.setClearColor(0,0);let u=new nr(o);h.environment=u.fromScene(new Oh,.04).texture,h.environmentIntensity=.32;let d=new pr("#fff3e3",3.3);d.position.set(55,46,55),d.target.position.set(21,0,26),d.castShadow=!0,d.shadow.mapSize.set(t.shadowMap??4096,t.shadowMap??4096),Object.assign(d.shadow.camera,{left:-62,right:62,top:54,bottom:-54,near:5,far:220}),d.shadow.bias=-25e-5,d.shadow.normalBias=.035,d.shadow.radius=2,h.add(d),h.add(d.target);let f=new so(n.sky,"#8f8466",.6);h.add(f);let m=new pr(n.fill,.35);m.position.set(-40,18,30),h.add(m);let x=[],g=!0,p=new We(27,l/c,.5,600),y=[],_=new At;h.add(_);let v=Hm();v.repeat.set(1/5,1/5);let R=new we({map:v,roughness:.95}),E=Xm();E.repeat.set(1/4,1/4);let A=new we({map:E,roughness:.95,polygonOffset:!0,polygonOffsetFactor:-1,polygonOffsetUnits:-1}),C=Wm();C.repeat.set(1/4,1/4);let S=new we({map:C,roughness:1,polygonOffset:!0,polygonOffsetFactor:-1,polygonOffsetUnits:-1}),M=(xt,Tt,b=0,N=0,X=0,W=0)=>(Tt.position.set(b,N,X),Tt.rotation.y=W,xt.add(Tt),Tt.name==="person"&&po(Tt,N),Tt),D=(xt,Tt)=>{let b=Fm(xt);return Tt&&gr(b,bi[Tt]??Tt),b},V=(xt,Tt)=>{let b=Fh(xt);return Tt&&Bh(b,Bm[Tt]??Tt),b},F=(xt,Tt=.2,b=.02,N="#c9b48a")=>{let X=new zt(new $t,ot(N,{roughness:.7}));X.castShadow=!0,_.add(X);let W=xt.map(()=>new w),k={update(){xt.forEach((Ct,Wt)=>Ct.isVector3?W[Wt].copy(Ct):Ct.getWorldPosition(W[Wt]));let bt=[];for(let Ct=0;Ct<W.length-1;Ct++)bt.push(Ym(W[Ct],W[Ct+1],typeof Tt=="number"?Tt:Tt[Ct],b));X.geometry.dispose(),X.geometry=bt.length===1?bt[0]:MS(bt)}};return y.push(k),k},K=(xt,Tt,b)=>{let N=new Qe,X=-xt/2,W=-Tt/2;return N.moveTo(X+b,W),N.lineTo(X+xt-b,W),N.quadraticCurveTo(X+xt,W,X+xt,W+b),N.lineTo(X+xt,W+Tt-b),N.quadraticCurveTo(X+xt,W+Tt,X+xt-b,W+Tt),N.lineTo(X+b,W+Tt),N.quadraticCurveTo(X,W+Tt,X,W+Tt-b),N.lineTo(X,W+b),N.quadraticCurveTo(X,W,X+b,W),N},$=(xt,Tt,b,N,X)=>{let W=new Zi(xt,8);W.rotateX(-Math.PI/2);let k=new zt(W,Tt);return k.position.set(b,N,X),k.receiveShadow=!0,k},U=()=>{let xt=new de({color:new Mt(n.rim).multiplyScalar(n.rimGlow),toneMapped:!1});return xt.userData.rim=1,xt},B=new we({color:n.side,vertexColors:!0,roughness:.5}),L=new we({color:n.side,roughness:.6}),J=[],st=xt=>{let Tt=zm({...xt,sideMaterial:B,bottomMaterial:L,rimColor:n.rim,rimGlow:n.rimGlow});return J.push(Tt),Tt},j={sheet:Eo.teal,trim:Eo.lime,pad:Eo.teal,cap:Eo.lime,top:Eo.green,vest:"#173a3b"},dt={world:_,add:M,person:D,horse:V,rope:F,updaters:x,glowM:U,slab:st,lawnM:R,gravelM:A,gallopM:S,rrShape:K,flat:$,SILK:j,BRAND:Eo,get theme(){return n}},{yard:_t,gal:q,galTop:at,anchors:mt}=Sg(dt),ct=Eg(dt,Kf.office),yt=Tg(dt,Kf.billing),Q=wg(dt,Kf.supplier);_.updateMatrixWorld(!0);let St=new w(15.2,.02,3.2);vr(dt,St,ct.top(-9,.02,-2.2),{lift:7,packets:4,speed:6}),vr(dt,at(22.5,.02,-1.8),ct.top(-8.6,.02,3.6),{lift:6,packets:3,speed:5.5});let ft=vr(dt,Q.top(-2.6,.02,2.2),ct.top(5.6,.02,-4.4),{lift:5,packets:2,speed:4.5});vr(dt,ct.top(1.5,.02,6.2),yt.top(2.6,.02,-7.4),{lift:8,packets:3,speed:6,kind:"card",cardTex:ag(0)});let G=vr(dt,ct.top(7.6,.02,5),yt.top(7,.02,-3.4),{lift:6,packets:2,speed:5});vr(dt,yt.top(-6,3,-3),yt.top(-8.6,4,-1),{lift:1.6,packets:2,speed:2.2,startPort:!1,endPort:!1});let Y=-10,P=[];for(let xt of J){let{w:Tt,d:b,r:N}=xt.userData.size,X=km(Tt+2,b+2,N+1),W=new de({map:X,transparent:!0,opacity:n.shadow,depthWrite:!1,toneMapped:!1,color:"#000000"});W.userData.shadow=1,P.push(W);let k=new zt(new Xe(1,1),W);k.rotation.x=-Math.PI/2,xt.updateMatrixWorld(!0);let bt=xt.getWorldPosition(new w),Ct=64/(128/Math.max(Tt+2,b+2));k.scale.set(Tt+2+Ct*2,b+2+Ct*2,1),k.rotation.z=-xt.rotation.y,k.position.set(bt.x-2.5,Y,bt.z-2),k.userData.noAO=!0,k.renderOrder=-1,k.castShadow=!1,k.receiveShadow=!1,_.add(k)}let ht=Pg(p,{accent:n.flow,dark:e!=="teal"});{let xt=yt.top(-1.7,4.6,-6.3),Tt=yt.owners.map(([b,N])=>{let X=yt.top(b,1.95,N),W=xt.clone().add(X).multiplyScalar(.5);return W.y+=1.5,{anchor:X,curve:new oi(xt.clone(),W,X.clone())}});Ig(ht,{...mt,board:ct.top(-5.6,2.9,-3.6),recPort:ct.top(-9,.4,-2.2),workPort:ct.top(-8.6,.4,3.6),billPort:ct.top(5.6,.3,-4.4),supplyCurve:ft.curve,updateCurve:G.curve,ownersMid:yt.top(8.7,2,-4.8),laptop:xt,owners:Tt,phone:yt.top(5.6,2.4,5.6),xero:yt.top(-8.7,3.8,-1.2),onPay:(b,N)=>{yt.flash.k=N},tagYard:mt.tag,tagOffice:ct.top(-2,-.5,7.05),tagBilling:yt.top(-12.05,-.5,3)})}let tt=t.labels!==!1;if(t.style!=="detail"&&(Fg(_),R.color.set(jh.lawn),S.color.set(jh.gallop),A.color.set(jh.gravel)),t.bake!==!1){let xt=J.map(b=>zg(b));_.userData.bake=xt.reduce((b,N)=>({before:b.before+N.before,after:b.after+N.after}),{before:0,after:0});let Tt=[];_.traverse(b=>{b.userData.dynamic&&Tt.push(b)}),Tt.forEach(b=>kg(b))}let ut=new Nh(p,s);ut.enableDamping=!0,ut.dampingFactor=.08,ut.minDistance=6,ut.maxDistance=170,ut.maxPolarAngle=1.42,ut.zoomSpeed=.8,ut.rotateSpeed=.6,ut.enableZoom=t.zoom!==!1,ut.enablePan=t.pan!==!1,ut.autoRotate=!!t.spin,ut.autoRotateSpeed=.35,ut.enabled=!!t.orbit;let rt=Ng(o,h,p,l,c,{ao:t.ao!==!1,bloom:t.bloom===!0,tilt:t.tilt!==!1&&!t.band,ui:ht});t.band&&(rt.grain.uniforms.amount.value=0);let It={top:.135,bottom:.865},Et=null,I=()=>{let xt=t.band?It.bottom-It.top:1,Tt=Math.min(c/xt,l*9/16),b=Tt*16/9,N=t.band?(It.top+It.bottom)/2:.5,X=Math.min(1.05,Math.max(.78,l/1600)),W=t.band?Math.min(2.4,Math.max(1,X/(b/1920))):1;Et={VW:b,VH:Tt,ox:(b-l)/2,oy:N*Tt-c/2,W:l,H:c,band:!!t.band,cs:t.cardScale??W},p.aspect=16/9,p.setViewOffset(b,Tt,Et.ox,Et.oy,l,c),p.updateProjectionMatrix(),ht.setFrame(Et,r)},T=xt=>xt,Z="hero",et=null,pt={focus:.5,band:.3,falloff:.35,amount:2},lt=xt=>{if(Object.assign(pt,xt),!Et){rt.setTilt(pt);return}let{VH:Tt,oy:b,H:N}=Et,X=Tt-b-N;rt.setTilt({...pt,focus:(pt.focus*Tt-X)/N,band:pt.band*Tt/N,falloff:pt.falloff*Tt/N})},Nt=(xt,Tt=!1)=>{let b=Za[xt]??Za.hero;if(Z=Za[xt]?xt:"hero",Tt||t.static||!p.userData.placed){p.position.set(...b.pos),ut.target.set(...b.target),p.fov=T(b.fov),p.updateProjectionMatrix(),ut.update(),lt(b.tilt),p.userData.placed=!0,et=null;return}et={t0:performance.now(),dur:1500,p0:p.position.clone(),q0:ut.target.clone(),f0:p.fov,tl0:{...pt},v:b,f1:T(b.fov)}},Rt=()=>{if(!et)return;let xt=Math.min(1,(performance.now()-et.t0)/et.dur),Tt=xt<.5?4*xt*xt*xt:1-Math.pow(-2*xt+2,3)/2,{v:b}=et,N=new w(...b.pos),X=new w(...b.target);p.position.lerpVectors(et.p0,N,Tt),p.position.y+=Math.sin(Math.PI*Tt)*et.p0.distanceTo(N)*.12,ut.target.lerpVectors(et.q0,X,Tt),p.fov=et.f0+(et.f1-et.f0)*Tt,p.updateProjectionMatrix();let W={};for(let k of Object.keys(b.tilt))W[k]=et.tl0[k]+(b.tilt[k]-et.tl0[k])*Tt;lt(W),xt>=1&&(et=null)};I(),Nt(t.view??"hero",!0),t.cam&&(p.position.set(t.cam[0],t.cam[1],t.cam[2]),ut.target.set(t.cam[3],t.cam[4],t.cam[5]),p.fov=t.cam[6]??30,p.updateProjectionMatrix(),ut.update(),rt.setTilt({amount:0}));let Lt=()=>{let[xt,Tt]=a();xt===l&&Tt===c||(l=xt,c=Tt,o.setSize(l,c,!1),rt.setSize(l,c),I(),lt({}),g=!0)},Kt=null;window.ResizeObserver&&(Kt=new ResizeObserver(Lt),Kt.observe(s)),ut.addEventListener("start",()=>{et=null});let vt=(xt,Tt)=>{if(!ht.scene.visible)return null;let b=s.getBoundingClientRect();return ht.hit(xt-b.left,Tt-b.top,b.width)},Ot=null,Jt=xt=>{Ot=[xt.clientX,xt.clientY]},jt=xt=>{if(!Ot||t.hotspots===!1||Math.hypot(xt.clientX-Ot[0],xt.clientY-Ot[1])>6){Ot=null;return}Ot=null;let Tt=vt(xt.clientX,xt.clientY);Tt&&(t.orbit&&Nt(Tt.id==="yard"?"yard":Tt.id),s.dispatchEvent(new CustomEvent("yard:hotspot",{bubbles:!0,detail:{id:Tt.id,title:Tt.title}})),t.onHotspot?.(Tt.id))},Vt=xt=>{xt.buttons||t.hotspots===!1||(s.style.cursor=vt(xt.clientX,xt.clientY)?"pointer":"")};s.addEventListener("pointerdown",Jt),s.addEventListener("pointerup",jt),s.addEventListener("pointermove",Vt);let he=!0,Qt=null;window.IntersectionObserver&&(Qt=new IntersectionObserver(xt=>{he=xt[xt.length-1].isIntersecting}),Qt.observe(s));let ue=0,H=0,wt=performance.now(),it=16,gt=wt,Ft=()=>{Ze=!1,g=!0,s.dispatchEvent(new CustomEvent("yard:slow",{bubbles:!0}))},Bt=()=>{let xt=performance.now(),Tt=xt-wt;if(wt=xt,!(xt-gt<3e3)){if(Tt>400){H+=1,H>=4&&(H=0,Ft());return}H=0,it+=(Tt-it)*.1,ue=Tt>50?ue+Math.min(Math.floor(Tt/50),8):Math.max(0,ue-1),ue>45&&(ue=0,rt.gtao&&rt.gtao.enabled?rt.gtao.enabled=!1:o.shadowMap.enabled&&d.shadow.mapSize.x>2048?(d.shadow.mapSize.set(2048,2048),d.shadow.map?.dispose(),d.shadow.map=null):r>1.01?(r=Math.max(1,r-.25),o.setPixelRatio(r),rt.composer.setPixelRatio(r),rt.setSize(l,c),ht.setFrame(Et,r)):it>90&&Ft())}},ne=()=>{rt.setBackground({bg:n.bg,dot:n.dot,vig:n.vig,edgeFade:n.edgeFade??0}),f.color.set(n.sky),m.color.set(n.fill),B.color.set(n.side),L.color.set(n.side),P.forEach(Tt=>{Tt.opacity=n.shadow});let xt=new Set;_.traverse(Tt=>{let b=Tt.material;!b||xt.has(b)||!b.userData||(xt.add(b),b.userData.rim&&(b.color.set(n.rim),b.userData.rim===1&&b.color.multiplyScalar(n.rimGlow)),b.userData.flow&&b.color.set(n.flow),b.userData.packet&&b.color.set(n.packet))}),ht.setTheme(n,e!=="teal"),g=!0};ne();let Ie=new bs,Re=t.time??null,ve=!!(window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches),Ze=t.play??!ve,_r=Re??(Ze?0:23.8),as=_r,Qn=t.speed??1,Cs=!0,To=0,Ri=()=>{let xt=Re??_r;for(let Tt of x)Tt(xt);Rt(),h.updateMatrixWorld(!0);for(let Tt of y)Tt.update();ut.update(),ht.scene.visible=tt&&Z==="hero"&&!et&&!t.cam,ht.update(Re??as),rt.render(xt),g=!1},Ps=()=>{if(!Cs)return;To=requestAnimationFrame(Ps);let xt=Math.min(Ie.getDelta(),.1);if(document.hidden||!he){wt=performance.now();return}Ze&&Re===null&&(_r+=xt,as+=xt*Qn),(Ze||g||et||t.orbit&&ut.enabled)&&(Ri(),Ze&&Bt())},wo,yr=new Promise(xt=>{wo=xt}),Ja=()=>{Cs&&(Ri(),Ie.getDelta(),wt=gt=performance.now(),wo(),t.static||Ps())},Ka=o.compileAsync?o.compileAsync(h,p).catch(()=>null):Promise.resolve();return Promise.race([Ka,new Promise(xt=>setTimeout(xt,1500))]).then(Ja),{renderer:o,scene:h,camera:p,controls:ut,post:rt,story:ht,firstFrame:yr,setView:Nt,setTheme:xt=>{xt==="light"&&(xt="white"),$i[xt]&&(e=xt,n=$i[xt],ne(),t.static&&Ri())},step:Ri,setTime(xt){Re=xt,as=xt,Ri()},setSpeed(xt){Qn=Math.max(.25,Math.min(3,+xt||1)),g=!0},get speed(){return Qn},get storyTime(){return((Re??as)%Gn+Gn)%Gn},setLabels(xt){tt=!!xt,g=!0,t.static&&Ri()},setPlaying(xt){Ze=!!xt,Ze&&Re!==null&&(as=Re,Re=null),g=!0},get playing(){return Ze},get labels(){return{visible:tt}},storyLength:Gn,dispose(){Cs=!1,cancelAnimationFrame(To),Kt?.disconnect(),Qt?.disconnect(),ut.dispose(),s.removeEventListener("pointerdown",Jt),s.removeEventListener("pointerup",jt),s.removeEventListener("pointermove",Vt),o.dispose()},get view(){return Z},get theme(){return e}}}function MS(s){let t=qa(s.map(e=>e.index?e.toNonIndexed():e),!1);return s.forEach(e=>e.dispose()),t}new URLSearchParams(location.search).get("debug")==="1"&&(window.THREE=Ye);function bS(s){let t=new URLSearchParams(s.dataset.query==="0"?"":location.search),e=s.dataset,n=r=>t.get(r)??e[r],i={};return n("view")&&(i.view=n("view")),n("t")!==void 0&&n("t")!==null&&(i.time=parseFloat(n("t"))),n("static")==="1"&&(i.static=!0),n("labels")==="0"&&(i.labels=!1),n("ao")==="0"&&(i.ao=!1),n("tilt")==="0"&&(i.tilt=!1),n("bloom")==="0"&&(i.bloom=!1),n("bloom")==="1"&&(i.bloom=!0),n("pr")&&(i.maxPixelRatio=parseFloat(n("pr"))),n("bake")==="0"&&(i.bake=!1),n("preserve")==="1"&&(i.preserve=!0),n("cam")&&(i.cam=n("cam").split(",").map(Number)),n("theme")&&(i.theme=n("theme")),n("style")&&(i.style=n("style")),n("zoom")==="0"&&(i.zoom=!1),n("pan")==="0"&&(i.pan=!1),n("spin")==="1"&&(i.spin=!0),n("orbit")==="1"&&(i.orbit=!0),n("play")==="0"&&(i.play=!1),n("play")==="1"&&(i.play=!0),n("speed")&&(i.speed=parseFloat(n("speed"))),n("band")==="1"&&(i.band=!0),n("cardScale")&&(i.cardScale=parseFloat(n("cardScale"))),n("hotspots")==="0"&&(i.hotspots=!1),i}var Oe=null,Qh=null;function os(){Oe&&(document.querySelectorAll("[data-yard-view]").forEach(s=>s.setAttribute("aria-pressed",String(s.getAttribute("data-yard-view")===Oe.view))),document.querySelectorAll("[data-yard-labels]").forEach(s=>s.setAttribute("aria-pressed",String(Oe.labels.visible))),document.querySelectorAll("[data-yard-play]").forEach(s=>{let t=s.querySelector("[data-label]")??s;s.dataset.labelPause?t.textContent=Oe.playing?s.dataset.labelPause:s.dataset.labelPlay??"Play":(s.setAttribute("aria-pressed",String(!Oe.playing)),t.textContent=Oe.playing?"Pause":"Play"),s.dataset.playing=String(Oe.playing)}),document.querySelectorAll("[data-yard-speed]").forEach(s=>s.setAttribute("aria-pressed",String(Math.abs(parseFloat(s.getAttribute("data-yard-speed"))-Oe.speed)<.01))),document.querySelectorAll("[data-yard-theme]").forEach(s=>{let t=s.getAttribute("data-yard-theme");s.setAttribute("aria-pressed",String((t==="light"?"white":t)===Oe.theme))}))}document.addEventListener("yard:hotspot",()=>os());document.addEventListener("yard:slow",()=>os());document.addEventListener("click",s=>{if(!Oe||!s.target.closest)return;let t=s.target.closest("[data-yard-view]");if(t){Oe.setView(t.getAttribute("data-yard-view")),os();return}if(s.target.closest("[data-yard-labels]")){Oe.setLabels(!Oe.labels.visible),os();return}if(s.target.closest("[data-yard-play]")){Oe.setPlaying(!Oe.playing),os();return}let i=s.target.closest("[data-yard-speed]");if(i){Oe.setSpeed(parseFloat(i.getAttribute("data-yard-speed"))),os();return}let r=s.target.closest("[data-yard-theme]");r&&(Oe.setTheme(r.getAttribute("data-yard-theme")),os())});var Gg=!document.fonts;if(document.fonts){let s=["400 20px Inter","500 20px Inter","600 20px Inter","700 20px Inter","500 20px Jost","600 20px Jost","700 20px Jost"];Promise.race([Promise.all(s.map(t=>document.fonts.load(t).catch(()=>null))),new Promise(t=>setTimeout(t,2500))]).then(()=>{Gg=!0})}var Wg=!1;eg.then(()=>{Wg=!0});function $h(){let s=document.querySelector("canvas[data-yard]");if(s&&!Oe&&!(Gg&&Wg)){setTimeout($h,100);return}if(s&&s!==Qh&&s.isConnected&&s.clientWidth>0){if(Oe)try{Oe.dispose()}catch{}Qh=s;try{Oe=Vg(s,bS(s)),window.__yard=Oe,os(),Oe.firstFrame.then(()=>requestAnimationFrame(()=>{window.__ready=!0,s.dispatchEvent(new CustomEvent("yard:ready",{bubbles:!0}))}))}catch(t){console.error("yard failed to start",t),window.__ready=!0,s.dispatchEvent(new CustomEvent("yard:error",{bubbles:!0}))}}Oe&&os(),setTimeout($h,Qh&&Qh.isConnected?1e3:150)}window.__yardViews=Object.keys(Za);document.readyState==="loading"?document.addEventListener("DOMContentLoaded",$h):$h();})();
/*! Bundled license information:

three/build/three.module.js:
  (**
   * @license
   * Copyright 2010-2024 Three.js Authors
   * SPDX-License-Identifier: MIT
   *)
*/
