// VetKlinik — sayfa etkileşimleri (kütüphane kullanılmadı)
(function () {
  "use strict";

  const $ = (sec, kok = document) => kok.querySelector(sec);
  const $$ = (sec, kok = document) => Array.from(kok.querySelectorAll(sec));

  // Bildirimleri kapatma ve 6 sn sonra başarı mesajını gizleme
  $$(".mesaj .kapat").forEach((b) => b.addEventListener("click", () => b.parentElement.remove()));
  $$(".mesaj-basari, .mesaj-bilgi").forEach((m) =>
    setTimeout(() => { m.style.opacity = "0"; setTimeout(() => m.remove(), 300); }, 6000));

  // data-onay olan formlarda onay sor
  $$("form[data-onay]").forEach((f) =>
    f.addEventListener("submit", (e) => { if (!confirm(f.dataset.onay)) e.preventDefault(); }));

  // Tıklanabilir tablo satırları
  $$("tr.tiklanir").forEach((tr) =>
    tr.addEventListener("click", (e) => { if (!e.target.closest("a,button,form")) location.href = tr.dataset.href; }));

  // Tablo içi arama
  $$(".tablo-filtre").forEach((girdi) => {
    const tablo = document.getElementById(girdi.dataset.tablo);
    if (!tablo) return;
    girdi.addEventListener("input", () => {
      const q = girdi.value.toLocaleLowerCase("tr");
      $$("tbody tr", tablo).forEach((tr) => {
        tr.style.display = tr.textContent.toLocaleLowerCase("tr").includes(q) ? "" : "none";
      });
    });
  });

  // Giriş sayfası: demo hesabı doldur
  $$(".demo-doldur").forEach((b) => b.addEventListener("click", () => {
    const e = $("input[name=email]"), s = $("input[name=sifre]");
    if (e) e.value = b.dataset.email;
    if (s) { s.value = "123456"; s.focus(); }
  }));

  // Hayvan formu: tür seçilince ırkları getir
  const turSec = $("#tur");
  if (turSec) {
    const irkSec = document.getElementById(turSec.dataset.irkHedef);
    const irklariYukle = async () => {
      irkSec.innerHTML = '<option value="">Yükleniyor…</option>';
      if (!turSec.value) { irkSec.innerHTML = '<option value="">Önce tür seçin</option>'; return; }
      const yanit = await fetch(`/api/irklar?tur=${turSec.value}`);
      const irklar = await yanit.json();
      irkSec.innerHTML = '<option value="">Seçin</option>' +
        irklar.map((i) => `<option value="${i.IrkID}">${i.IrkAdi}</option>`).join("");
      if (irkSec.dataset.secili) { irkSec.value = irkSec.dataset.secili; irkSec.dataset.secili = ""; }
    };
    turSec.addEventListener("change", irklariYukle);
    if (turSec.value) irklariYukle();
  }

  // Randevu al: veteriner + tarih seçilince müsait saatleri getir
  const randevuForm = $("#randevu-form");
  if (randevuForm) {
    const vet = $("#veteriner"), tarih = $("#tarih"), saat = $("#saat");
    const kutu = $("#saatler"), gonder = $("#randevu-gonder");
    const saatleriYukle = async () => {
      saat.value = ""; gonder.disabled = true;
      if (!vet.value || !tarih.value) {
        kutu.innerHTML = '<span class="soluk">Veteriner ve tarih seçince müsait saatler burada görünür.</span>';
        return;
      }
      kutu.innerHTML = '<span class="soluk">Yükleniyor…</span>';
      const yanit = await fetch(`/api/musait-saatler?veteriner=${vet.value}&tarih=${tarih.value}`);
      const saatler = await yanit.json();
      if (!saatler.length) {
        const pazar = new Date(tarih.value + "T00:00").getDay() === 0;
        kutu.innerHTML = `<span class="soluk">${pazar ? "Klinik pazar günü kapalı." : "Bu gün için boş saat kalmadı."} Başka bir gün seçin.</span>`;
        return;
      }
      kutu.innerHTML = "";
      saatler.forEach((s) => {
        const b = document.createElement("button");
        b.type = "button"; b.className = "saat-btn"; b.textContent = s;
        b.addEventListener("click", () => {
          $$(".saat-btn", kutu).forEach((x) => x.classList.remove("secili"));
          b.classList.add("secili"); saat.value = s; gonder.disabled = false;
        });
        kutu.appendChild(b);
      });
    };
    vet.addEventListener("change", saatleriYukle);
    tarih.addEventListener("change", saatleriYukle);
    if (vet.value && tarih.value) saatleriYukle();
  }

  // Aşı uygula: sonraki tarihi önizle
  const asiSec = $("#asi-sec"), asiTarih = $("#asi-tarih"), sonraki = $("#sonraki-tarih");
  if (asiSec && asiTarih && sonraki) {
    const hesapla = () => {
      const op = asiSec.selectedOptions[0];
      if (!op || !op.dataset.gun || !asiTarih.value) return;
      const d = new Date(asiTarih.value + "T00:00");
      d.setDate(d.getDate() + parseInt(op.dataset.gun, 10));
      sonraki.innerHTML = `Sonraki aşı tarihi: <strong>${d.toLocaleDateString("tr-TR")}</strong>`;
    };
    asiSec.addEventListener("change", hesapla);
    asiTarih.addEventListener("change", hesapla);
  }

  // Reçete: seçilen ilacın stok ve tutar bilgisi
  const ilacSec = $("#ilac-sec"), ilacMiktar = $("#ilac-miktar"), ilacBilgi = $("#ilac-bilgi");
  if (ilacSec && ilacMiktar && ilacBilgi) {
    const goster = () => {
      const op = ilacSec.selectedOptions[0];
      if (!op || !op.value) { ilacBilgi.textContent = ""; return; }
      const stok = parseInt(op.dataset.stok, 10), fiyat = parseFloat(op.dataset.fiyat);
      const miktar = parseInt(ilacMiktar.value || "0", 10);
      ilacMiktar.max = stok;
      const tutar = (fiyat * miktar).toLocaleString("tr-TR", { minimumFractionDigits: 2 });
      ilacBilgi.innerHTML = `Stok: ${stok} ${op.dataset.birim} · Birim fiyat: ${fiyat.toLocaleString("tr-TR", { minimumFractionDigits: 2 })} ₺ · Tutar: <strong>${tutar} ₺</strong>` +
        (miktar > stok ? ' <span class="rozet rozet-kirmizi">stok yetersiz</span>' : "");
    };
    ilacSec.addEventListener("change", goster);
    ilacMiktar.addEventListener("input", goster);
  }

  // Ödeme: açık hesap seçilince kalan tutarı doldur
  const odemeMuayene = $("#odeme-muayene"), odemeTutar = $("#odeme-tutar");
  if (odemeMuayene && odemeTutar) {
    const doldur = () => {
      const op = odemeMuayene.selectedOptions[0];
      if (op) { odemeTutar.value = op.dataset.kalan; odemeTutar.max = op.dataset.kalan; }
    };
    odemeMuayene.addEventListener("change", doldur);
    $$(".odeme-sec").forEach((b) => b.addEventListener("click", () => {
      odemeMuayene.value = b.dataset.muayene; doldur(); odemeTutar.focus();
    }));
    doldur();
  }
})();
