/* AksaraScan: interaksi dan animasi halaman */
(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const kurangiGerak = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const formatID = (n, d) => n.toLocaleString("id-ID", { minimumFractionDigits: d, maximumFractionDigits: d });

  /* ---------- judul hero: pecah per huruf ---------- */
  const pecahHuruf = (el, mulai = 0) => {
    const kata = el.textContent.split(" ");
    el.textContent = "";
    let i = 0;
    kata.forEach((k, n) => {
      const bungkus = document.createElement("span");
      bungkus.className = "kata";            // satu kata tidak boleh terpotong
      [...k].forEach((c) => {
        const s = document.createElement("span");
        s.className = "huruf";
        s.textContent = c;
        s.style.setProperty("--i", i++);
        if (mulai) s.style.setProperty("--d0", mulai + "s");
        bungkus.appendChild(s);
      });
      el.appendChild(bungkus);
      if (n < kata.length - 1) el.appendChild(document.createTextNode(" "));
    });
  };
  pecahHuruf($("#judulHero"));

  /* ---------- aksara melayang di latar hero ---------- */
  const latar = $("#latarAksara");
  const huruf = "ꦲꦤꦕꦫꦏꦢꦠꦱꦮꦭᬳᬦᬘᬭᬓᬤᬢᬲᬯᬮᮠᮔᮎᮛᮊᮓᮒᮞᮝᮜ";
  const jumlah = innerWidth < 700 ? 14 : 28;
  for (let i = 0; i < jumlah; i++) {
    const s = document.createElement("span");
    s.textContent = [...huruf][Math.floor(Math.random() * [...huruf].length)];
    const besar = 1.4 + Math.random() * 4.2;
    s.style.cssText = `left:${Math.random() * 100}%; top:${10 + Math.random() * 80}%; font-size:${besar}rem;
      --durasi:${14 + Math.random() * 14}s; --tunda:${-Math.random() * 20}s; --o:${(0.05 + Math.random() * 0.14).toFixed(2)};
      --r0:${-15 + Math.random() * 30}deg; --r1:${-15 + Math.random() * 30}deg;`;
    latar.appendChild(s);
  }
  // efek parallax kecil mengikuti kursor
  if (!kurangiGerak) {
    addEventListener("mousemove", (e) => {
      const x = (e.clientX / innerWidth - 0.5) * 18, y = (e.clientY / innerHeight - 0.5) * 18;
      latar.style.transform = `translate(${x}px, ${y}px)`;
    });
  }

  /* ---------- navigasi: latar saat menggulir & tautan aktif ---------- */
  const nav = $("#nav");
  const tautan = $$(".nav-link a");
  const cekGulir = () => {
    nav.classList.toggle("gulir", scrollY > 30);
    let aktif = null;
    $$("section[id]").forEach((s) => { if (s.getBoundingClientRect().top < innerHeight * 0.4) aktif = s.id; });
    tautan.forEach((a) => a.classList.toggle("aktif", a.getAttribute("href") === "#" + aktif));
  };
  addEventListener("scroll", cekGulir, { passive: true });
  cekGulir();

  /* ---------- angka menghitung naik ---------- */
  const hitungNaik = (el, target, desimal, durasi = 1600) => {
    if (kurangiGerak) { el.textContent = formatID(target, desimal); return; }
    const mulai = performance.now();
    const langkah = (t) => {
      const p = Math.min((t - mulai) / durasi, 1);
      const e = 1 - Math.pow(1 - p, 4);
      el.textContent = formatID(target * e, desimal);
      if (p < 1) requestAnimationFrame(langkah);
    };
    requestAnimationFrame(langkah);
  };

  /* ---------- munculkan elemen saat terlihat di layar ---------- */
  const pengamat = new IntersectionObserver((entri) => {
    entri.forEach((en) => {
      if (!en.isIntersecting) return;
      en.target.classList.add("tampak");
      $$(".hitung", en.target).forEach((h) => {
        if (h.dataset.selesai) return;
        h.dataset.selesai = 1;
        hitungNaik(h, parseFloat(h.dataset.nilai), parseInt(h.dataset.desimal || 0));
      });
      pengamat.unobserve(en.target);
    });
  }, { threshold: 0.15 });
  $$(".ungkap").forEach((el) => pengamat.observe(el));

  /* ---------- galeri laporan ---------- */
  $$(".galeri-tab button").forEach((b) => b.addEventListener("click", () => {
    $$(".galeri-tab button").forEach((x) => x.classList.toggle("aktif", x === b));
    $$(".galeri-isi").forEach((g) => g.classList.toggle("aktif", g.id === "galeri-" + b.dataset.galeri));
  }));

  /* ---------- pilihan model (segmen dengan sorotan meluncur) ---------- */
  let modelDipilih = $(".segmen button.aktif")?.dataset.model || "cnn";
  const segmen = $("#pilihModel");
  const sorot = $(".segmen-sorot", segmen);
  const geserSorot = () => {
    const b = $("button.aktif", segmen);
    if (!b) return;
    sorot.style.width = b.offsetWidth + "px";
    sorot.style.transform = `translateX(${b.offsetLeft - 4}px)`;
  };
  $$("button", segmen).forEach((b) => b.addEventListener("click", () => {
    $$("button", segmen).forEach((x) => x.classList.toggle("aktif", x === b));
    modelDipilih = b.dataset.model;
    geserSorot();
    if (berkasTerakhir) kirim(berkasTerakhir);   // ulangi prediksi dengan model baru
  }));
  addEventListener("resize", geserSorot);
  requestAnimationFrame(geserSorot);

  /* ---------- tab unggah / tulis ---------- */
  $$(".tab-input button").forEach((b) => b.addEventListener("click", () => {
    $$(".tab-input button").forEach((x) => x.classList.toggle("aktif", x === b));
    $$(".isi-tab").forEach((t) => t.classList.toggle("aktif", t.id === "tab-" + b.dataset.tab));
  }));

  /* ---------- unggah: klik, seret, tempel ---------- */
  const zona = $("#zona"), inputFile = $("#inputFile");
  inputFile.addEventListener("change", () => inputFile.files[0] && kirim(inputFile.files[0]));
  ["dragenter", "dragover"].forEach((ev) => zona.addEventListener(ev, (e) => { e.preventDefault(); zona.classList.add("seret"); }));
  ["dragleave", "drop"].forEach((ev) => zona.addEventListener(ev, (e) => { e.preventDefault(); zona.classList.remove("seret"); }));
  zona.addEventListener("drop", (e) => { const f = e.dataTransfer.files[0]; if (f) kirim(f); });
  addEventListener("paste", (e) => {
    const f = [...(e.clipboardData?.files || [])].find((x) => x.type.startsWith("image/"));
    if (f) { kirim(f); $("#coba").scrollIntoView({ behavior: "smooth" }); }
  });

  /* ---------- kanvas menulis aksara ---------- */
  const kanvas = $("#kanvas"), ctx = kanvas.getContext("2d");
  const petunjuk = $("#petunjukKanvas");
  let menggambar = false, adaCoretan = false, titikAkhir = null;
  const bersihkan = () => {
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, kanvas.width, kanvas.height);
    adaCoretan = false; petunjuk.style.opacity = 1;
  };
  bersihkan();
  const posisi = (e) => {
    const r = kanvas.getBoundingClientRect();
    return { x: (e.clientX - r.left) * (kanvas.width / r.width), y: (e.clientY - r.top) * (kanvas.height / r.height) };
  };
  kanvas.addEventListener("pointerdown", (e) => {
    menggambar = true; titikAkhir = posisi(e); kanvas.setPointerCapture(e.pointerId);
    petunjuk.style.opacity = 0;
  });
  kanvas.addEventListener("pointermove", (e) => {
    if (!menggambar) return;
    const p = posisi(e);
    ctx.strokeStyle = "#1d1611"; ctx.lineWidth = +$("#tebal").value; ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.beginPath(); ctx.moveTo(titikAkhir.x, titikAkhir.y); ctx.lineTo(p.x, p.y); ctx.stroke();
    titikAkhir = p; adaCoretan = true;
  });
  ["pointerup", "pointercancel", "pointerleave"].forEach((ev) => kanvas.addEventListener(ev, () => (menggambar = false)));
  $("#hapusKanvas").addEventListener("click", bersihkan);
  $("#kirimKanvas").addEventListener("click", () => {
    if (!adaCoretan) { kanvas.parentElement.animate([{ transform: "translateX(0)" }, { transform: "translateX(-8px)" }, { transform: "translateX(8px)" }, { transform: "translateX(0)" }], { duration: 350 }); return; }
    kanvas.toBlob((blob) => kirim(new File([blob], "tulisan-tangan.png", { type: "image/png" })), "image/png");
  });

  /* ---------- kirim ke server & tampilkan hasil ---------- */
  const kosong = $("#kosong"), proses = $("#proses"), wadah = $("#hasil");
  let berkasTerakhir = null;

  async function kirim(berkas) {
    berkasTerakhir = berkas;
    kosong.hidden = true;
    wadah.innerHTML = "";
    $("#pratinjau").src = URL.createObjectURL(berkas);
    proses.hidden = false;
    if (innerWidth < 900) $("#kolomHasil").scrollIntoView({ behavior: "smooth", block: "start" });

    const data = new FormData();
    data.append("image", berkas);
    data.append("model", modelDipilih);
    const mulai = performance.now();
    try {
      const res = await fetch("/api/predict", { method: "POST", body: data });
      const json = await res.json();
      // biarkan animasi pindai terlihat minimal sekitar 0,9 detik
      await new Promise((r) => setTimeout(r, Math.max(0, 900 - (performance.now() - mulai))));
      proses.hidden = true;
      if (!res.ok) throw new Error(json.error || "Terjadi kesalahan.");
      tampilkan(json);
    } catch (err) {
      proses.hidden = true;
      wadah.className = "";
      wadah.innerHTML = `<div class="peringatan"><b>!</b><span>${err.message}</span></div>`;
    }
  }

  function tampilkan(json) {
    wadah.className = json.hasil.length > 1 ? "dua" : "";
    if (!json.kertas) {
      wadah.insertAdjacentHTML("beforeend", `<div class="peringatan"><b>!</b><span>Gambar ini tidak tampak seperti tulisan di atas kertas terang.
        Model hanya mengenal 4 jenis aksara, jadi hasilnya bisa tidak bermakna.</span></div>`);
    } else if (Math.max(...json.hasil.map((h) => h.yakin)) < 0.6) {
      wadah.insertAdjacentHTML("beforeend", `<div class="peringatan"><b>!</b><span>Keyakinan model rendah. Coba foto yang lebih jelas atau tulisan yang lebih tegas.</span></div>`);
    }

    json.hasil.forEach((h, k) => {
      const kartu = $("#tplHasil").content.firstElementChild.cloneNode(true);
      const jeda = k * 0.18;
      kartu.style.setProperty("--d", jeda + "s");
      $(".kh-model", kartu).textContent = h.model;
      $(".kh-ms", kartu).textContent = h.ms + " ms";
      $(".kh-contoh", kartu).textContent = h.contoh;
      $(".kh-daerah", kartu).textContent = h.daerah;
      $(".kh-ket", kartu).textContent = h.ket;
      const nama = $(".kh-nama", kartu);
      nama.textContent = h.nama;
      pecahHuruf(nama, jeda + 0.35);

      // bar peluang
      const peluang = $(".kh-peluang", kartu);
      h.peluang.forEach((p, i) => {
        peluang.insertAdjacentHTML("beforeend",
          `<div class="pb ${i === 0 ? "utama" : ""}" style="--d:${(jeda + 0.5 + i * 0.1).toFixed(2)}s; --w:${(p.p * 100).toFixed(1)}%">
            <span>${p.label}</span><div class="jalur"><i></i></div><span>${formatID(p.p * 100, 1)}%</span></div>`);
      });

      // perbandingan Grad-CAM dengan slider
      if (h.gradcam) {
        const cam = $(".banding-cam", kartu);
        cam.hidden = false;
        $(".cam-asli", cam).src = json.input;
        $(".cam-panas", cam).src = h.gradcam;
        const bingkai = $(".cam-bingkai", cam), geser = $(".cam-geser", cam);
        const atur = (v) => bingkai.style.setProperty("--pos", v + "%");
        geser.addEventListener("input", () => atur(geser.value));
        // sapuan otomatis sekali supaya pengguna tahu bisa digeser
        if (!kurangiGerak) {
          const t0 = performance.now() + (jeda + 1.2) * 1000;
          const sapu = (t) => {
            const p = (t - t0) / 1800;
            if (p < 0) return requestAnimationFrame(sapu);
            const v = p >= 1 ? 50 : 50 + Math.sin(p * Math.PI * 2) * 40;
            atur(v); geser.value = v;
            if (p < 1) requestAnimationFrame(sapu);
          };
          requestAnimationFrame(sapu);
        }
      } else {
        $(".cam-kosong", kartu).hidden = false;
      }

      wadah.appendChild(kartu);

      // cincin keyakinan & angka persen
      const lingkar = 2 * Math.PI * 52;
      const isi = $(".cincin-isi", kartu);
      setTimeout(() => (isi.style.strokeDashoffset = lingkar * (1 - h.yakin)), (jeda + 0.15) * 1000);
      setTimeout(() => hitungNaik($(".kh-persen", kartu), h.yakin * 100, 1, 1400), (jeda + 0.2) * 1000);
    });
  }
})();
