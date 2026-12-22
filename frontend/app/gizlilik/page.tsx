import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Gizlilik (taslak) — Finva", robots: { index: false } };

const SECTIONS = [
  ["Hangi veriler tutulur", "E-posta, ad soyad, şifrenin geri çevrilemeyen özeti ve senin girdiğin finansal kayıtlar, sohbet mesajları ile bildirimler."],
  ["Banka bağlantısı", "Finva bankalara bağlanmaz; banka veya kart şifresi, kart numarası istemez."],
  ["Yapay zekâ sağlayıcısı", "Yapay zekâ anahtarı tanımlıysa, açık uçlu sorun ve ilgili kayıtların Google Gemini servisine gönderilir; genel sorularda tablolarındaki son kayıtlar da buna dahildir. Anahtar yoksa hiçbir veri dışarı gitmez."],
  ["Çerezler", "Yalnızca oturum çerezleri kullanılır. Reklam veya izleme çerezi yoktur."],
  ["Hakların", "Ayarlar sayfasından bütün verini indirebilir veya hesabını kalıcı olarak silebilirsin."],
];

export default function PrivacyPage() {
  return (
    <main className="mx-auto min-h-screen max-w-2xl px-5 py-12 text-gray-300">
      <Link className="text-sm text-finva-300 hover:underline" href="/">
        ← Ana sayfa
      </Link>
      <h1 className="mt-4 text-3xl font-bold text-white">Gizlilik</h1>
      <p className="mt-4 rounded-lg border border-amber-500/40 bg-amber-500/10 p-4 text-sm text-amber-200">
        Bu metin taslaktır. Veri sorumlusunun kimliği, iletişim adresi, saklama süreleri ve barındırma ülkesi eklenmeli ve
        bir hukukçu tarafından KVKK açısından incelenmelidir.
      </p>
      {SECTIONS.map(([title, body]) => (
        <section className="mt-8" key={title}>
          <h2 className="text-lg font-semibold text-white">{title}</h2>
          <p className="mt-2 leading-relaxed">{body}</p>
        </section>
      ))}
    </main>
  );
}
