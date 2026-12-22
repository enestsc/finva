import { BarChart3, Building2, CalendarClock, Download, Lock, ShieldCheck, Sparkles, Trash2, TrendingUp, Wallet } from "lucide-react";
import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { cookies } from "next/headers";

export const metadata: Metadata = {
  title: "Finva — paranın nerede olduğunu tek ekranda gör",
  description:
    "Harcamalar, banka bakiyeleri, kart son ödeme günleri, yatırımlar ve küçük işletme nakit akışı tek yerde. Türkçe.",
};

const AUDIENCES = [
  {
    icon: Wallet,
    title: "Bireysel",
    lead: "Ay sonunu sürprizsiz gör.",
    points: ["Harcama takibi ve aylık bütçe", "Banka bazında bakiye ve net varlık", "Kart kesim ve son ödeme günleri, uygulama içi hatırlatma"],
    image: "/screens/harcama-takibi.png",
  },
  {
    icon: TrendingUp,
    title: "Yatırımcı",
    lead: "Portföyünü borcunla birlikte oku.",
    points: ["Hisse, fon, altın, döviz ve kripto kayıtları", "Maliyet, güncel değer ve getiri", "Fiyatları sen girersin; otomatik fiyat akışı yok"],
    image: "/screens/bireysel-yatirim.png",
  },
  {
    icon: Building2,
    title: "Küçük işletme",
    lead: "Tahsilat ve giderleri birlikte izle.",
    points: ["Fatura ve gecikme takibi", "Nakit akışı projeksiyonu", "Personel ve sabit gider kayıtları"],
    image: "/screens/sirket.png",
  },
];

const TRUST = [
  { icon: ShieldCheck, title: "Kayıtların sana ait", body: "Her kullanıcının verisi veritabanı düzeyinde (satır bazlı güvenlik) ayrılır." },
  { icon: Lock, title: "Banka şifresi istemez", body: "Finva bankana bağlanmaz. Yalnızca senin yazdığın rakamları tutar." },
  { icon: Download, title: "Verini al", body: "Bütün kayıtlarını istediğin an tek dosya olarak indirebilirsin." },
  { icon: Trash2, title: "Verini sil", body: "Ayarlar'dan hesabını ve bütün verilerini kalıcı olarak silebilirsin." },
];

const primary = "rounded-lg bg-finva-600 px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-finva-700";
const secondary = "rounded-lg border border-surface-border px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-white/5";

export default function LandingPage() {
  const signedIn = cookies().has("access_token");
  return (
    <div className="min-h-screen bg-surface text-white">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
        <span className="flex items-center gap-2 text-lg font-semibold">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-finva-600">
            <Sparkles className="h-4 w-4" />
          </span>
          Finva
        </span>
        <nav className="flex items-center gap-2">
          {signedIn ? (
            <Link className="rounded-lg bg-finva-600 px-4 py-2 text-sm font-semibold hover:bg-finva-700" href="/panel">
              Panele git
            </Link>
          ) : (
            <>
              <Link className="px-3 py-2 text-sm text-gray-300 hover:text-white" href="/login">
                Giriş yap
              </Link>
              <Link className="rounded-lg bg-finva-600 px-4 py-2 text-sm font-semibold hover:bg-finva-700" href="/register">
                Hesap aç
              </Link>
            </>
          )}
        </nav>
      </header>

      <main>
        <section className="mx-auto max-w-6xl px-5 pb-16 pt-12 text-center">
          <h1 className="mx-auto max-w-3xl text-balance text-4xl font-bold leading-tight tracking-tight sm:text-5xl">
            Paran nerede, ne zaman ne ödeyeceksin: tek ekranda
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-balance text-lg text-gray-300">
            Harcamalarını, banka bakiyelerini, kart ve kredi günlerini, yatırımlarını ve işletmenin nakit akışını bir
            yerde tut. Sorularını Türkçe sor.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <Link className={primary} href="/register">
              Hesap aç
            </Link>
            <a className={secondary} href="#kimler">
              Neler yapıyor?
            </a>
          </div>
          <figure className="mt-14">
            <Image
              alt="Finva genel bakış ekranı: banka toplamı, aylık harcama, borç, yatırım ve yaklaşan ödemeler"
              className="mx-auto h-auto w-full max-w-5xl rounded-2xl border border-surface-border shadow-2xl shadow-finva-900/40"
              height={900}
              priority
              src="/screens/bireysel.png"
              width={1440}
            />
            <figcaption className="mt-3 text-xs text-gray-400">Ekran görüntüleri demo verisiyle alınmıştır.</figcaption>
          </figure>
        </section>

        <section className="mx-auto max-w-6xl space-y-16 px-5 py-12" id="kimler">
          {AUDIENCES.map((item, index) => (
            <div className="grid items-center gap-8 lg:grid-cols-2" key={item.title}>
              <div className={index % 2 ? "lg:order-2" : ""}>
                <p className="flex items-center gap-2 text-sm font-semibold text-finva-300">
                  <item.icon className="h-4 w-4" /> {item.title}
                </p>
                <h2 className="mt-2 text-2xl font-bold sm:text-3xl">{item.lead}</h2>
                <ul className="mt-4 space-y-2 text-gray-300">
                  {item.points.map((point) => (
                    <li className="flex gap-3" key={point}>
                      <span aria-hidden className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-finva-400" />
                      {point}
                    </li>
                  ))}
                </ul>
              </div>
              <Image
                alt={`${item.title} ekranı`}
                className="h-auto w-full rounded-xl border border-surface-border"
                height={900}
                src={item.image}
                width={1440}
              />
            </div>
          ))}
        </section>

        <section className="mx-auto max-w-6xl px-5 py-12">
          <h2 className="text-2xl font-bold">Güven, açıkça</h2>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {TRUST.map((item) => (
              <div className="rounded-xl border border-surface-border bg-surface-card/60 p-5" key={item.title}>
                <item.icon className="h-5 w-5 text-finva-300" />
                <h3 className="mt-3 font-semibold">{item.title}</h3>
                <p className="mt-1 text-sm text-gray-300">{item.body}</p>
              </div>
            ))}
          </div>
          <p className="mt-6 flex items-start gap-2 text-sm text-gray-400">
            <BarChart3 className="mt-0.5 h-4 w-4 shrink-0" />
            Finva bir kayıt ve takip aracıdır; yatırım danışmanlığı vermez. Hesaplamalar girdiğin verilere dayanan
            tahminlerdir.
          </p>
        </section>

        <section className="mx-auto max-w-6xl px-5 py-16 text-center">
          <CalendarClock className="mx-auto h-8 w-8 text-finva-300" />
          <h2 className="mt-3 text-2xl font-bold">Bir sonraki son ödeme gününü kaçırma</h2>
          <Link className={`${primary} mt-6 inline-block`} href="/register">
            Hesap aç
          </Link>
        </section>
      </main>

      <footer className="border-t border-surface-border">
        <div className="mx-auto flex max-w-6xl flex-wrap justify-between gap-3 px-5 py-6 text-sm text-gray-400">
          <span>Finva</span>
          <Link className="hover:text-white" href="/gizlilik">
            Gizlilik (taslak)
          </Link>
        </div>
      </footer>
    </div>
  );
}
