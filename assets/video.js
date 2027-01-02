// 紹介動画：画像を押したときだけ YouTube のプレーヤーを読み込む
document.addEventListener("click", function (ev) {
    var a = ev.target.closest && ev.target.closest("a.video-open");
    if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button) return;
    ev.preventDefault();
    var f = document.createElement("iframe");
    f.src = "https://www.youtube-nocookie.com/embed/" + a.dataset.video + "?autoplay=1&playsinline=1&rel=0&hl=" + document.documentElement.lang;
    f.title = a.dataset.title;
    f.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    f.allowFullscreen = true;
    f.referrerPolicy = "strict-origin-when-cross-origin";
    a.replaceWith(f);
    f.focus({ preventScroll: true });
});
