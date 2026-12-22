/* AksaraScan: efek visual tambahan (progres gulir, sorot kursor, kartu miring 3D,
   tombol magnetik, dan kartu pratinjau di hero) */
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const kurangiGerak = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const sentuh = matchMedia("(hover: none)").matches;

  // lepas kelas animasi masuk setelah selesai, supaya efek miring 3D bisa bekerja
  $$(".muncul").forEach((el) => el.addEventListener("animationend", (e) => {
    if (e.target === el) el.classList.remove("muncul");
  }));

  /* ---------- bar progres gulir ---------- */
  const progres = $("#progresGulir");
  const aturProgres = () => {
    const maks = document.documentElement.scrollHeight - innerHeight;
    progres.style.transform = `scaleX(${maks > 0 ? scrollY / maks : 0})`;
  };
  addEventListener("scroll", aturProgres, { passive: true });
  aturProgres();

  /* ---------- sorot cahaya mengikuti kursor di hero ---------- */
  const hero = $(".hero");
  hero.addEventListener("pointermove", (e) => {
    const r = hero.getBoundingClientRect();
    hero.style.setProperty("--mx", `${e.clientX - r.left}px`);
    hero.style.setProperty("--my", `${e.clientY - r.top}px`);
  });

  if (!kurangiGerak && !sentuh) {
    /* ---------- kartu miring 3D mengikuti kursor ---------- */
    $$("[data-miring]").forEach((el) => {
      const kekuatan = el.classList.contains("hero-pamer") ? 10 : 7;
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
        el.style.transition = "transform .1s ease-out";
        el.style.transform = `perspective(900px) rotateX(${(0.5 - y) * kekuatan}deg) rotateY(${(x - 0.5) * kekuatan}deg)`;
        el.style.setProperty("--gx", `${x * 100}%`);
        el.style.setProperty("--gy", `${y * 100}%`);
      });
      el.addEventListener("pointerleave", () => {
        el.style.transition = "transform .7s cubic-bezier(.2,.75,.2,1)";
        el.style.transform = "";
      });
    });

    /* ---------- tombol magnetik ---------- */
    $$(".tombol").forEach((b) => {
      b.addEventListener("pointermove", (e) => {
        const r = b.getBoundingClientRect();
        const x = e.clientX - r.left - r.width / 2, y = e.clientY - r.top - r.height / 2;
        b.style.transform = `translate(${x * 0.18}px, ${y * 0.25}px)`;
      });
      b.addEventListener("pointerleave", () => (b.style.transform = ""));
    });
  }

  /* ---------- kartu pratinjau di hero: bergantian menampilkan aksara ---------- */
  const contoh = [
    { aks: "ꦲꦏ꧀ꦱꦫ", nama: "Aksara Jawa", p: 97.8, model: "Custom CNN" },
    { aks: "ᬅᬓ᭄ᬱᬭ", nama: "Aksara Bali", p: 94.6, model: "MobileNetV2" },
    { aks: "ᮃᮊ᮪ᮞᮛ", nama: "Aksara Sunda", p: 99.1, model: "Custom CNN" },
    { aks: "Mbojo", nama: "Aksara Bima", p: 99.6, model: "MobileNetV2" },
  ];
  const elAks = $("#pamerAksara"), elNama = $("#pamerNama"), elPersen = $("#pamerPersen");
  const elBar = $("#pamerBar"), elModel = $("#pamerModel"), kanvas = $(".pamer-kanvas");
  if (!elAks) return;
  let ke = 0;
  const hitung = (target) => {
    if (kurangiGerak) { elPersen.textContent = target.toLocaleString("id-ID", { minimumFractionDigits: 1 }) + "%"; return; }
    const mulai = performance.now();
    const langkah = (t) => {
      const p = Math.min((t - mulai) / 1100, 1), e = 1 - Math.pow(1 - p, 3);
      elPersen.textContent = (target * e).toLocaleString("id-ID", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + "%";
      if (p < 1) requestAnimationFrame(langkah);
    };
    requestAnimationFrame(langkah);
  };
  const tampil = () => {
    const c = contoh[ke % contoh.length];
    elAks.textContent = c.aks;
    elNama.textContent = c.nama;
    elModel.textContent = c.model;
    elAks.classList.remove("tulis"); kanvas.classList.remove("pindai");
    void elAks.offsetWidth;                         // mulai ulang animasi
    elAks.classList.add("tulis"); kanvas.classList.add("pindai");
    elBar.style.width = "0%";
    setTimeout(() => { elBar.style.width = c.p + "%"; hitung(c.p); }, 350);
    ke++;
  };
  setTimeout(tampil, 900);
  if (!kurangiGerak) setInterval(tampil, 3200);
})();
