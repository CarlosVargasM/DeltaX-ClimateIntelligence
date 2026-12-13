export function velocity(x,y,u,theta,a){const c=Math.cos(theta),s=Math.sin(theta),X=x*c+y*s,Y=-x*s+y*c,r2=X*X+Y*Y;if(r2<=a*a)return [0,0];const f=a*a/(r2*r2),v=u*(1-f*(X*X-Y*Y)),w=-2*u*f*X*Y;return [v*c-w*s,v*s+w*c]} 
export function plume(x,y,u,k){if(x<=0||u<=0||k<=0)return 0;const t=x/u;return Math.exp(-y*y/(4*k*t))/Math.sqrt(4*Math.PI*k*t)}
