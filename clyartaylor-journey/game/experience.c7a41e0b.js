const n="modulepreload",M=function(l,v){return l[0]==="."?new URL(l,v).href:l},r={},o=function(v,Z,s){if(!Z||Z.length===0)return v();const a=document.getElementsByTagName("link");return Promise.all(Z.map(h=>{if(h=M(h,s),h in r)return;r[h]=!0;const c=h.endsWith(".css"),i=c?'[rel="stylesheet"]':"";if(!!s)for(let e=a.length-1;e>=0;e--){const m=a[e];if(m.href===h&&(!c||m.rel==="stylesheet"))return}else if(document.querySelector(`link[href="${h}"]${i}`))return;const t=document.createElement("link");if(t.rel=c?"stylesheet":n,c||(t.as="script",t.crossOrigin=""),t.href=h,document.head.appendChild(t),c)return new Promise((e,m)=>{t.addEventListener("load",e),t.addEventListener("error",()=>m(new Error(`Unable to preload CSS for ${h}`)))})})).then(()=>v()).catch(h=>{const c=new Event("vite:preloadError",{cancelable:!0});if(c.payload=h,window.dispatchEvent(c),!c.defaultPrevented)throw h})};function d(){const l=document;return!!~l.location.search.indexOf("oldbrowser")||!!function(){try{if(!1 in l.createElement("script"))throw 1;new Function('import("")'),new PointerEvent({}),(Z=>{for(let s of[]);})();let{w:v}={w:async(...Z)=>await Z(),b(Z){}};[v]=Object.values({t:0})}catch{return!0}}()}const p=`
	<p class="preloader-counter">0</p>
	<div class="preloader-composition">

		<div class="c1-container cloud-container">
			<img class="cloud-1" src="game/img/cloud-1.png" alt="" draggable="false">
		</div>
		<div class="c2-container cloud-container">
			<img class="cloud-2" src="game/img/cloud-2.png" alt="" draggable="false">
		</div>
		<div class="c3-container cloud-container">
			<img class="cloud-3" src="game/img/cloud-3.png" alt="" draggable="false">
		</div>

		<div class="zepellin-wrapper">
			<div class="zepellin-container">
				<img class="zepellin" src="game/img/zp-van-dark.png" alt="" draggable="false">

				<div class="small-cloud-container smc-1">
					<img class="small-cloud full-cloud" src="game/img/cloud-s.png" alt="" draggable="false">
				</div>
				<div class="small-cloud-container smc-2">
					<img class="small-cloud full-cloud" src="game/img/cloud-s.png" alt="" draggable="false">
				</div>

			</div>
		</div>

	</div>

	<figure class="preloader-background-top"></figure>
	<figure class="preloader-background-bot"></figure>
`;function w(l){const v=document;v.readyState[0]==="l"?v.addEventListener("DOMContentLoaded",l):l()}w(async()=>{const l=window.MM_EXPERIENCE_CONFIG??{};let v=l.assetsPath??"/";v.endsWith("/")||(v+="/"),v==="//"&&(v="/"),window.MM_EXPERIENCE_CONFIG=l,l.resolveUrl=(h="")=>(h.startsWith("/")&&(h=h.slice(1)),v+h);const Z=document.getElementById("mm-experience-wrapper"),s=document.createElement("aside");if(s.id="mm-preloader-wrapper",s.innerHTML=p,Z.parentNode.insertBefore(s,Z),Z.setAttribute("tabindex","-1"),d()){const h=(await o(()=>import("./OldBrowserFallback.771beb5d.js"),[],import.meta.url)).default;h(!0);const c=document.getElementById("mm-preloader-wrapper");c&&c.remove();return}(await o(()=>import("./app.c7a41e0b.js").then(h=>h.p),[window.MM_EXPERIENCE_CONFIG.resolveUrl("app.c7a41e0b.js"),window.MM_EXPERIENCE_CONFIG.resolveUrl("vendors/vendors.a233fc08.js"),window.MM_EXPERIENCE_CONFIG.resolveUrl("app.c7a41e0b.css")],import.meta.url)).default()});export{o as _};
