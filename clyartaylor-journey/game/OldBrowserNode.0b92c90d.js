const r=e=>{const s=e.split(".").reduce((t,o)=>t?t[o]:null,window._locale);return s||e},n=`
<section class="old-browser">
	<div class="wrapper">
		<h1>${r("OLD-title")}</h1>
		<p>${r("OLD-text")}</p>
	</div>
	<div class="background" />
</section>
`;export{n as default};
