/* AksaraScan: animasi lanjutan
   1. aksara ditulis goresan demi goresan   5. latar jaringan saraf di hero
   2. layar pembuka (intro)                 6. (lapisan CNN: lihat efek2.css)
   3. jejak tinta mengikuti kursor          7. alur kerja bercerita saat di-scroll
   4. ledakan aksara saat model yakin       8. kartu hasil berbalik */
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const kurangiGerak = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const sentuh = matchMedia("(hover: none)").matches;
  const NS = "http://www.w3.org/2000/svg";

  /* ======================= 1. aksara ditulis goresan ======================= */
  // Setiap huruf adalah kontur dari font Noto. Garis tepinya "digambar" dulu
  // (stroke-dashoffset), lalu isinya diwarnai, seperti tinta yang ditorehkan.
  window.tulisAksara = (wadah, kunci, { durasi = 1400, warna = "currentColor", tebal } = {}) => {
    const data = (window.AKSARA_JALUR || {})[kunci];
    if (!data) return null;
    wadah.innerHTML = "";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", data.vb);
    svg.setAttribute("class", "svg-aksara");
    const lebarVB = parseFloat(data.vb.split(" ")[2]);
    const garis = tebal || lebarVB / 260;
    const jeda = durasi / Math.max(data.d.length, 1) * 0.55;
    data.d.forEach((d, i) => {
      const p = document.createElementNS(NS, "path");
      p.setAttribute("d", d);
      p.setAttribute("fill", warna);
      p.setAttribute("fill-opacity", "0");
      p.setAttribute("stroke", warna);
      p.setAttribute("stroke-width", garis);
      p.setAttribute("stroke-linejoin", "round");
      svg.appendChild(p);
      if (kurangiGerak) { p.setAttribute("fill-opacity", "1"); p.setAttribute("stroke-width", 0); return; }
      const panjang = p.getTotalLength();
      p.style.strokeDasharray = panjang;
      p.style.strokeDashoffset = panjang;
      const mulai = i * jeda;
      p.animate([{ strokeDashoffset: panjang }, { strokeDashoffset: 0 }],
        { duration: durasi * 0.75, delay: mulai, easing: "cubic-bezier(.45,.05,.35,1)", fill: "forwards" });
      p.animate([{ fillOpacity: 0 }, { fillOpacity: 1 }],
        { duration: durasi * 0.45, delay: mulai + durasi * 0.55, easing: "ease-out", fill: "forwards" });
      p.animate([{ strokeWidth: garis }, { strokeWidth: 0 }],
        { duration: durasi * 0.4, delay: mulai + durasi * 0.75, fill: "forwards" });
    });
    wadah.appendChild(svg);
    return svg;
  };

  /* ======================= 2. layar pembuka ======================= */
  const intro = $("#intro");
  const selesaiIntro = () => {
    if (!intro || intro.classList.contains("buka")) return;
    intro.classList.add("buka");
    document.body.classList.remove("intro-jalan");
    try { sessionStorage.setItem("aksarascan-intro", "1"); } catch (e) { /* abaikan */ }
    setTimeout(() => intro.remove(), 1300);
  };
  let sudahLihat = false;
  try { sudahLihat = sessionStorage.getItem("aksarascan-intro") === "1"; } catch (e) { /* abaikan */ }
  if (!intro) {
    document.body.classList.remove("intro-jalan");
  } else if (sudahLihat || kurangiGerak) {
    intro.remove();
    document.body.classList.remove("intro-jalan");
  } else {
    window.tulisAksara($("#introAksara"), "intro", { durasi: 1900, warna: "#A9C8F5" });
    intro.addEventListener("click", selesaiIntro);
    setTimeout(selesaiIntro, 2900);
  }

  /* ======================= 3. jejak tinta di kursor ======================= */
  const kanvasTinta = $("#jejakTinta");
  if (kanvasTinta && !sentuh && !kurangiGerak) {
    const g = kanvasTinta.getContext("2d");
    let titik = [], berjalan = false;
    const ukur = () => {
      const r = devicePixelRatio || 1;
      kanvasTinta.width = innerWidth * r; kanvasTinta.height = innerHeight * r;
      g.setTransform(r, 0, 0, r, 0, 0);
    };
    ukur(); addEventListener("resize", ukur);
    const gambar = () => {
      const kini = performance.now();
      titik = titik.filter((t) => kini - t.w < 650);
      g.clearRect(0, 0, innerWidth, innerHeight);
      for (let i = 1; i < titik.length; i++) {
        const a = titik[i - 1], b = titik[i];
        const umur = 1 - (kini - b.w) / 650;
        const cepat = Math.min(Math.hypot(b.x - a.x, b.y - a.y), 40);
        g.strokeStyle = `rgba(91,141,239,${0.55 * umur})`;
        g.lineWidth = Math.max(1, (9 - cepat * 0.18) * umur);
        g.lineCap = "round";
        g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(b.x, b.y); g.stroke();
      }
      if (titik.length) requestAnimationFrame(gambar); else berjalan = false;
    };
    addEventListener("pointermove", (e) => {
      if (e.pointerType !== "mouse") return;
      titik.push({ x: e.clientX, y: e.clientY, w: performance.now() });
      if (!berjalan) { berjalan = true; requestAnimationFrame(gambar); }
    }, { passive: true });
  }

  /* ======================= 4. ledakan aksara saat model yakin ======================= */
  const HURUF = [..."ꦲꦤꦕꦫꦏꦢꦠꦱꦮꦭᬳᬦᬘᬭᬓᬤᬢᬲᬯᬮᮠᮔᮎᮛᮊᮓᮒᮞᮝᮜ"];
  const ledakan = (asal, jumlah = 26) => {
    if (kurangiGerak) return;
    const r = asal.getBoundingClientRect();
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    for (let i = 0; i < jumlah; i++) {
      const s = document.createElement("span");
      s.className = "percikan aks";
      s.textContent = HURUF[Math.floor(Math.random() * HURUF.length)];
      s.style.left = cx + "px"; s.style.top = cy + "px";
      s.style.fontSize = (0.9 + Math.random() * 1.4) + "rem";
      s.style.color = ["#3D6FD8", "#5B8DEF", "#A9C8F5", "#2BA6C4", "#7C8CF0"][i % 5];
      document.body.appendChild(s);
      const sudut = Math.random() * Math.PI * 2, jarak = 90 + Math.random() * 170;
      const dx = Math.cos(sudut) * jarak, dy = Math.sin(sudut) * jarak - 40;
      s.animate([
        { transform: "translate(-50%,-50%) scale(.2) rotate(0deg)", opacity: 0 },
        { transform: `translate(calc(-50% + ${dx * 0.6}px), calc(-50% + ${dy * 0.6}px)) scale(1.1) rotate(${Math.random() * 120 - 60}deg)`, opacity: 1, offset: 0.35 },
        { transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy + 70}px)) scale(.8) rotate(${Math.random() * 240 - 120}deg)`, opacity: 0 },
      ], { duration: 1300 + Math.random() * 600, easing: "cubic-bezier(.2,.75,.3,1)", fill: "forwards" }).onfinish = () => s.remove();
    }
  };
  document.addEventListener("hasil-tampil", (e) => {
    e.detail.kartu.forEach((kartu, i) => {
      const h = e.detail.hasil[i];
      if (h && h.yakin >= 0.9) setTimeout(() => ledakan($(".cincin", kartu)), 900 + i * 250);
    });
  });

  /* ======================= 5. latar jaringan saraf di hero ======================= */
  const kanvasJaring = $("#jaringan");
  if (kanvasJaring && !kurangiGerak) {
    const hero = kanvasJaring.parentElement, g = kanvasJaring.getContext("2d");
    let simpul = [], tikus = null, tampak = true, W = 0, H = 0;
    const siapkan = () => {
      const r = devicePixelRatio || 1;
      W = hero.clientWidth; H = hero.clientHeight;
      kanvasJaring.width = W * r; kanvasJaring.height = H * r; g.setTransform(r, 0, 0, r, 0, 0);
      const n = Math.min(90, Math.round(W * H / 16000));
      simpul = Array.from({ length: n }, () => ({
        x: Math.random() * W, y: Math.random() * H,
        vx: (Math.random() - 0.5) * 0.35, vy: (Math.random() - 0.5) * 0.35, r: 1.2 + Math.random() * 1.8,
        fase: Math.random() * Math.PI * 2,
      }));
    };
    siapkan(); addEventListener("resize", siapkan);
    hero.addEventListener("pointermove", (e) => { const r = hero.getBoundingClientRect(); tikus = { x: e.clientX - r.left, y: e.clientY - r.top }; });
    hero.addEventListener("pointerleave", () => (tikus = null));
    new IntersectionObserver(([en]) => (tampak = en.isIntersecting)).observe(hero);
    const BATAS = 135;
    const langkah = (t) => {
      requestAnimationFrame(langkah);
      if (!tampak) return;
      g.clearRect(0, 0, W, H);
      for (const s of simpul) {
        s.x += s.vx; s.y += s.vy;
        if (s.x < 0 || s.x > W) s.vx *= -1;
        if (s.y < 0 || s.y > H) s.vy *= -1;
        if (tikus) {                               // simpul sedikit tertarik ke kursor
          const dx = tikus.x - s.x, dy = tikus.y - s.y, d = Math.hypot(dx, dy);
          if (d < 200) { s.x += dx * 0.004; s.y += dy * 0.004; }
        }
      }
      for (let i = 0; i < simpul.length; i++) {
        const a = simpul[i];
        for (let j = i + 1; j < simpul.length; j++) {
          const b = simpul[j], d = Math.hypot(a.x - b.x, a.y - b.y);
          if (d < BATAS) {
            g.strokeStyle = `rgba(169,200,245,${(1 - d / BATAS) * 0.22})`;
            g.lineWidth = 1; g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(b.x, b.y); g.stroke();
          }
        }
        if (tikus) {
          const d = Math.hypot(a.x - tikus.x, a.y - tikus.y);
          if (d < 190) {
            g.strokeStyle = `rgba(91,141,239,${(1 - d / 190) * 0.6})`;
            g.lineWidth = 1.2; g.beginPath(); g.moveTo(a.x, a.y); g.lineTo(tikus.x, tikus.y); g.stroke();
          }
        }
        const kedip = 0.45 + 0.35 * Math.sin(t / 700 + a.fase);   // simpul "menyala" bergantian
        g.fillStyle = `rgba(169,200,245,${kedip})`;
        g.beginPath(); g.arc(a.x, a.y, a.r, 0, Math.PI * 2); g.fill();
      }
    };
    requestAnimationFrame(langkah);
  }

  /* ======================= 7. alur kerja bercerita saat di-scroll ======================= */
  const layar = $("#layarCerita");
  if (layar) {
    const titikLayar = $$(".layar-titik i");
    const aktifkan = (n) => {
      if (layar.dataset.tahap === String(n)) return;
      layar.dataset.tahap = n;
      $$(".cerita-langkah li").forEach((li) => li.classList.toggle("aktif", li.dataset.tahap === String(n)));
      titikLayar.forEach((t) => t.classList.toggle("aktif", t.dataset.ke === String(n)));
    };
    const amati = new IntersectionObserver((entri) => {
      entri.forEach((en) => { if (en.isIntersecting) aktifkan(en.target.dataset.tahap); });
    }, { rootMargin: "-45% 0px -45% 0px" });
    $$(".cerita-langkah li").forEach((li) => amati.observe(li));
    titikLayar.forEach((t) => t.addEventListener("click", () =>
      $(`.cerita-langkah li[data-tahap="${t.dataset.ke}"]`).scrollIntoView({ behavior: "smooth", block: "center" })));
    $$(".cerita-langkah li")[0]?.classList.add("aktif");
    titikLayar[0]?.classList.add("aktif");
  }

  /* ======================= 8. kartu hasil berbalik ======================= */
  const sapuSlider = (kartu) => {
    const bingkai = $(".cam-bingkai", kartu), geser = $(".cam-geser", kartu);
    if (!bingkai || kurangiGerak) return;
    const t0 = performance.now() + 650;
    const sapu = (t) => {
      const p = (t - t0) / 1800;
      if (p < 0) return requestAnimationFrame(sapu);
      const v = p >= 1 ? 50 : 50 + Math.sin(p * Math.PI * 2) * 42;
      bingkai.style.setProperty("--pos", v + "%"); geser.value = v;
      if (p < 1) requestAnimationFrame(sapu);
    };
    requestAnimationFrame(sapu);
  };
  document.addEventListener("click", (e) => {
    const tombol = e.target.closest(".kh-balik");
    if (!tombol) return;
    const kartu = tombol.closest(".kartu-hasil");
    const keBelakang = !kartu.classList.contains("terbalik");
    kartu.classList.toggle("terbalik", keBelakang);
    if (keBelakang) sapuSlider(kartu);
  });

  /* ======================= tambahan: kartu pratinjau hero memakai goresan ======================= */
  window.PAMER_KUNCI = ["jawa", "bali", "sunda", "bima"];
})();
