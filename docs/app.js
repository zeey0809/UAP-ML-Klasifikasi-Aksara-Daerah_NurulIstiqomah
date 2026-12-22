/* AksaraScan (versi TensorFlow.js): interaksi, animasi, dan prediksi langsung di browser */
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
    if (b.dataset.model === modelDipilih) return;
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

  /* ---------- model TensorFlow.js (berjalan di browser) ---------- */
  const DATA = window.AKSARA_DATA;
  const UKURAN = 128;
  const MODEL = {};
  const statusModel = $("#statusModel");
  const isiStatus = $(".status-isi", statusModel);
  const teksStatus = $(".status-teks", statusModel);
  let totalUnduh = {};
  const aturProgres = () => {
    const nilai = Object.values(totalUnduh);
    const p = nilai.reduce((a, b) => a + b, 0) / DATA.model.length;
    isiStatus.style.transform = `scaleX(${p})`;
    teksStatus.textContent = `Memuat model ke browser… ${Math.round(p * 100)}%`;
  };
  const siapModel = (async () => {
    await tf.ready();
    for (const m of DATA.model) {
      totalUnduh[m.kunci] = 0;
      const model = await tf.loadLayersModel(m.berkas, {
        onProgress: (p) => { totalUnduh[m.kunci] = p; aturProgres(); },
      });
      // pisahkan model: bagian sampai lapisan konvolusi terakhir, dan "kepala" sesudahnya (untuk Grad-CAM)
      const lapis = model.getLayer(m.last_conv);
      const fitur = tf.model({ inputs: model.inputs, outputs: lapis.output });
      const kepala = model.layers.slice(model.layers.indexOf(lapis) + 1);
      // bobot Dense terakhir, untuk menghitung logit (skor sebelum softmax) pada Grad-CAM
      const [Wakhir, bAkhir] = kepala[kepala.length - 1].getWeights();
      tf.tidy(() => model.predict(tf.zeros([1, UKURAN, UKURAN, 3])));   // pemanasan
      MODEL[m.kunci] = { ...m, model, fitur, kepala, Wakhir, bAkhir };
    }
    statusModel.classList.add("siap");
    teksStatus.textContent = `Model siap · berjalan di browser (${tf.getBackend()})`;
    isiStatus.style.transform = "scaleX(1)";
  })().catch((e) => {
    statusModel.classList.add("gagal");
    teksStatus.textContent = "Model gagal dimuat. Muat ulang halaman.";
    console.error(e);
  });

  // samakan PERSIS dengan praproses Python (PIL): latar putih -> resize bicubic -> pad ke 128 x 128
  const muatGambar = (berkas) => new Promise((ok, gagal) => {
    const img = new Image();
    img.onload = () => ok(img);
    img.onerror = () => gagal(new Error("File ini bukan gambar yang bisa dibaca."));
    img.src = URL.createObjectURL(berkas);
  });
  const bulatPython = (x) => {               // round() Python: .5 dibulatkan ke genap
    const f = Math.floor(x), d = x - f;
    if (Math.abs(d - 0.5) < 1e-9) return f % 2 === 0 ? f : f + 1;
    return Math.round(x);
  };
  const kubik = (x) => {                     // filter bicubic PIL (a = -0.5)
    const a = -0.5; x = Math.abs(x);
    if (x < 1) return ((a + 2) * x - (a + 3)) * x * x + 1;
    if (x < 2) return (((x - 5) * x + 8) * x - 4) * a;
    return 0;
  };
  const koefisien = (masuk, keluar) => {
    const skala = masuk / keluar, fs = Math.max(skala, 1), dukungan = 2 * fs, daftar = [];
    for (let i = 0; i < keluar; i++) {
      const pusat = (i + 0.5) * skala;
      const awal = Math.max(Math.trunc(pusat - dukungan + 0.5), 0);
      const akhir = Math.min(Math.trunc(pusat + dukungan + 0.5), masuk);
      const w = []; let total = 0;
      for (let x = awal; x < akhir; x++) { const v = kubik((x - pusat + 0.5) / fs); w.push(v); total += v; }
      daftar.push({ awal, w: w.map((v) => (total ? v / total : 0)) });
    }
    return daftar;
  };
  const jepit = (v) => (v < 0 ? 0 : v > 255 ? 255 : Math.round(v));
  function ubahUkuran(src, w, h, nw, nh) {   // src: RGB Float32Array w*h*3
    let tmp = src, tw = w;
    if (nw !== w) {                          // lintasan horizontal dulu, seperti PIL
      const k = koefisien(w, nw); tmp = new Float32Array(nw * h * 3);
      for (let y = 0; y < h; y++) for (let x = 0; x < nw; x++) {
        const { awal, w: ws } = k[x]; let r = 0, g = 0, b = 0;
        for (let j = 0; j < ws.length; j++) { const o = (y * w + awal + j) * 3; r += src[o] * ws[j]; g += src[o + 1] * ws[j]; b += src[o + 2] * ws[j]; }
        const o2 = (y * nw + x) * 3; tmp[o2] = jepit(r); tmp[o2 + 1] = jepit(g); tmp[o2 + 2] = jepit(b);
      }
      tw = nw;
    }
    if (nh === h) return tmp;
    const k = koefisien(h, nh), out = new Float32Array(tw * nh * 3);
    for (let y = 0; y < nh; y++) {
      const { awal, w: ws } = k[y];
      for (let x = 0; x < tw; x++) {
        let r = 0, g = 0, b = 0;
        for (let j = 0; j < ws.length; j++) { const o = ((awal + j) * tw + x) * 3; r += tmp[o] * ws[j]; g += tmp[o + 1] * ws[j]; b += tmp[o + 2] * ws[j]; }
        const o2 = (y * tw + x) * 3; out[o2] = jepit(r); out[o2 + 1] = jepit(g); out[o2 + 2] = jepit(b);
      }
    }
    return out;
  }
  const keKanvas128 = (img) => {
    // 1) gambar di atas latar putih pada ukuran asli (maks 2000 px supaya tetap cepat)
    let W = img.naturalWidth, H = img.naturalHeight;
    const batas = 2000 / Math.max(W, H);
    if (batas < 1) { W = Math.round(W * batas); H = Math.round(H * batas); }
    const c0 = document.createElement("canvas"); c0.width = W; c0.height = H;
    const g0 = c0.getContext("2d", { willReadFrequently: true });
    g0.fillStyle = "#fff"; g0.fillRect(0, 0, W, H); g0.drawImage(img, 0, 0, W, H);
    const d0 = g0.getImageData(0, 0, W, H).data, rgb = new Float32Array(W * H * 3);
    for (let i = 0, j = 0; i < d0.length; i += 4, j += 3) { rgb[j] = d0[i]; rgb[j + 1] = d0[i + 1]; rgb[j + 2] = d0[i + 2]; }
    // 2) ukuran baru seperti ImageOps.contain, lalu posisi tengah seperti ImageOps.pad
    let nw, nh;
    if (W / H > 1) { nw = UKURAN; nh = Math.max(1, bulatPython(H / W * UKURAN)); }
    else if (W / H < 1) { nh = UKURAN; nw = Math.max(1, bulatPython(W / H * UKURAN)); }
    else { nw = nh = UKURAN; }
    const kecil = ubahUkuran(rgb, W, H, nw, nh);
    const ox = bulatPython((UKURAN - nw) * 0.5), oy = bulatPython((UKURAN - nh) * 0.5);
    const c = document.createElement("canvas"); c.width = c.height = UKURAN;
    const g = c.getContext("2d", { willReadFrequently: true });
    const out = g.createImageData(UKURAN, UKURAN); out.data.fill(255);
    for (let y = 0; y < nh; y++) for (let x = 0; x < nw; x++) {
      const s = (y * nw + x) * 3, t = ((y + oy) * UKURAN + x + ox) * 4;
      out.data[t] = kecil[s]; out.data[t + 1] = kecil[s + 1]; out.data[t + 2] = kecil[s + 2];
    }
    g.putImageData(out, 0, 0);
    return c;
  };
  const praproses = (raw, mode) => (mode === "scale_01" ? raw.div(255) : raw.div(127.5).sub(1));

  // peta warna "jet" seperti cv2.COLORMAP_JET
  const jet = (v) => {
    const r = Math.min(Math.max(1.5 - Math.abs(4 * v - 3), 0), 1);
    const g = Math.min(Math.max(1.5 - Math.abs(4 * v - 2), 0), 1);
    const b = Math.min(Math.max(1.5 - Math.abs(4 * v - 1), 0), 1);
    return [r * 255, g * 255, b * 255];
  };

  function gradCam(m, x, kelas) {
    const peta = tf.tidy(() => {
      const A = m.fitur.predict(x);
      // skor kelas = LOGIT (sebelum softmax), supaya peta tidak kosong saat model sangat yakin
      const fungsi = (a) => {
        let y = a;
        for (const l of m.kepala.slice(0, -1)) y = l.apply(y);
        return tf.matMul(y, m.Wakhir).add(m.bAkhir).gather([kelas], 1).sum();
      };
      const grad = tf.grad(fungsi)(A);
      const bobot = grad.mean([0, 1, 2]);
      let cam = A.squeeze([0]).mul(bobot).sum(-1).relu();
      const maks = cam.max();
      cam = cam.div(maks.add(1e-8));
      return tf.image.resizeBilinear(cam.expandDims(-1), [UKURAN, UKURAN], false, true).squeeze();   // half-pixel, sama seperti TF/OpenCV
    });
    const nilai = peta.dataSync(); const maks = Math.max(...nilai);
    peta.dispose();
    return maks > 1e-6 ? nilai : null;
  }

  function tumpuk(kanvasAsli, nilai) {
    const c = document.createElement("canvas");
    c.width = c.height = UKURAN;
    const g = c.getContext("2d");
    const asli = kanvasAsli.getContext("2d", { willReadFrequently: true }).getImageData(0, 0, UKURAN, UKURAN);
    const out = g.createImageData(UKURAN, UKURAN);
    for (let i = 0; i < nilai.length; i++) {
      const [r, gg, b] = jet(nilai[i]);
      out.data[i * 4] = asli.data[i * 4] * 0.55 + r * 0.45;
      out.data[i * 4 + 1] = asli.data[i * 4 + 1] * 0.55 + gg * 0.45;
      out.data[i * 4 + 2] = asli.data[i * 4 + 2] * 0.55 + b * 0.45;
      out.data[i * 4 + 3] = 255;
    }
    g.putImageData(out, 0, 0);
    return c.toDataURL("image/png");
  }

  async function klasifikasi(berkas, mode) {
    await siapModel;
    if (!Object.keys(MODEL).length) throw new Error("Model belum berhasil dimuat.");
    const img = await muatGambar(berkas);
    const kanvas = keKanvas128(img);
    const daftar = mode === "both" ? Object.keys(MODEL) : [mode];
    const raw = tf.tidy(() => tf.browser.fromPixels(kanvas).toFloat());
    const kertas = tf.tidy(() => raw.mean(-1).greater(150).mean().dataSync()[0] > 0.5);
    const hasil = [];
    for (const k of daftar) {
      const m = MODEL[k];
      const x = tf.tidy(() => praproses(raw, m.preprocess).expandDims(0));
      const t0 = performance.now();
      const probs = Array.from(tf.tidy(() => m.model.predict(x)).dataSync());
      const ms = performance.now() - t0;
      const idx = probs.indexOf(Math.max(...probs));
      const cam = gradCam(m, x, idx);
      x.dispose();
      const info = DATA.aksara[DATA.labels[idx]];
      hasil.push({
        kunci: k, model: m.nama, label: DATA.labels[idx], ...info,
        yakin: probs[idx],
        peluang: probs.map((p, i) => ({ label: DATA.labels[i], p })).sort((a, b) => b.p - a.p),
        gradcam: cam ? tumpuk(kanvas, cam) : null,
        ms: Math.round(ms * 10) / 10,
      });
    }
    raw.dispose();
    return { input: kanvas.toDataURL("image/png"), kertas, hasil };
  }

  /* ---------- proses & tampilkan hasil ---------- */
  const kosong = $("#kosong"), proses = $("#proses"), wadah = $("#hasil");
  let berkasTerakhir = null, nomorPermintaan = 0;

  async function kirim(berkas) {
    const nomor = ++nomorPermintaan;
    berkasTerakhir = berkas;
    kosong.hidden = true;
    wadah.innerHTML = "";
    $("#pratinjau").src = URL.createObjectURL(berkas);
    proses.hidden = false;
    if (innerWidth < 900) $("#kolomHasil").scrollIntoView({ behavior: "smooth", block: "start" });
    const mulai = performance.now();
    try {
      await new Promise((r) => setTimeout(r, 60));          // beri waktu animasi pindai mulai
      const json = await klasifikasi(berkas, modelDipilih);
      // biarkan animasi pindai terlihat minimal sekitar 0,9 detik
      await new Promise((r) => setTimeout(r, Math.max(0, 900 - (performance.now() - mulai))));
      if (nomor !== nomorPermintaan) return;   // ada permintaan yang lebih baru
      proses.hidden = true;
      tampilkan(json);
    } catch (err) {
      if (nomor !== nomorPermintaan) return;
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
