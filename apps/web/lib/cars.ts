// Car makes and models sold in Egypt, with Arabic and English names.
// A model entry is "Arabic~English:body", body s = sedan, h = hatchback, u = SUV, p = pickup.

export type Body = "s" | "h" | "u" | "p";
export type Model = { ar: string; en: string; body: Body };
export type Brand = { id: string; ar: string; en: string; pop?: number; models: Model[] };

const M = (s: string): Model[] =>
  s.split("|").map((e) => {
    const [names, body] = e.split(":");
    const [ar, en] = names.split("~");
    return { ar, en: en || ar, body: body as Body };
  });

export const BRANDS: Brand[] = [
  { id: 'hyundai', ar: 'هيونداي', en: 'Hyundai', pop: 1, models: M('إلنترا~Elantra:s|أكسنت~Accent:s|فيرنا~Verna:s|i10:h|i20:h|i30:h|توسان~Tucson:u|كريتا~Creta:u|سانتافي~Santa Fe:u|بايون~Bayon:u|ماتريكس~Matrix:h|جيتز~Getz:h') },
  { id: 'kia', ar: 'كيا', en: 'Kia', pop: 1, models: M('سيراتو~Cerato:s|ريو~Rio:h|بيكانتو~Picanto:h|بيجاس~Pegas:s|K5:s|سبورتاج~Sportage:u|سورينتو~Sorento:u|سيلتوس~Seltos:u|سونيت~Sonet:u|سول~Soul:h|كارينز~Carens:u') },
  { id: 'toyota', ar: 'تويوتا', en: 'Toyota', pop: 1, models: M('كورولا~Corolla:s|ياريس~Yaris:h|بيلتا~Belta:s|كامري~Camry:s|كورولا كروس~Corolla Cross:u|C-HR:u|RAV4:u|راش~Rush:u|فورتشنر~Fortuner:u|لاند كروزر~Land Cruiser:u|هايلكس~Hilux:p') },
  { id: 'nissan', ar: 'نيسان', en: 'Nissan', pop: 1, models: M('صني~Sunny:s|سنترا~Sentra:s|تيدا~Tiida:h|جوك~Juke:u|قشقاي~Qashqai:u|كيكس~Kicks:u|إكس تريل~X-Trail:u|باترول~Patrol:u|نافارا~Navara:p') },
  { id: 'chevrolet', ar: 'شيفروليه', en: 'Chevrolet', pop: 1, models: M('أوبترا~Optra:s|أفيو~Aveo:s|لانوس~Lanos:s|كروز~Cruze:s|ماليبو~Malibu:s|سبارك~Spark:h|كابتيفا~Captiva:u|تاهو~Tahoe:u') },
  { id: 'renault', ar: 'رينو', en: 'Renault', pop: 1, models: M('لوجان~Logan:s|تاليانت~Taliant:s|فلوانس~Fluence:s|ميجان~Megane:s|سانديرو~Sandero:h|سانديرو ستيبواي~Sandero Stepway:h|كليو~Clio:h|داستر~Duster:u|كادجار~Kadjar:u|أوسترال~Austral:u') },
  { id: 'mg', ar: 'إم جي', en: 'MG', pop: 1, models: M('MG 3:h|MG 5:s|MG 6:s|MG One:u|MG ZS:u|MG HS:u|MG RX5:u') },
  { id: 'skoda', ar: 'سكودا', en: 'Skoda', pop: 1, models: M('أوكتافيا~Octavia:s|سوبيرب~Superb:s|رابيد~Rapid:s|فابيا~Fabia:h|سكالا~Scala:h|كاميك~Kamiq:u|كاروك~Karoq:u|كودياك~Kodiaq:u') },
  { id: 'audi', ar: 'أودي', en: 'Audi', models: M('A3:s|A4:s|A5:s|A6:s|A7:s|A8:s|Q2:u|Q3:u|Q5:u|Q7:u|Q8:u') },
  { id: 'baic', ar: 'بايك', en: 'BAIC', models: M('U5:s|X3:u|X5:u|X7:u') },
  { id: 'bmw', ar: 'بي إم دبليو', en: 'BMW', models: M('1 Series:h|2 Series:s|3 Series:s|4 Series:s|5 Series:s|7 Series:s|i4:s|X1:u|X2:u|X3:u|X4:u|X5:u|X6:u|X7:u|iX:u') },
  { id: 'byd', ar: 'بي واي دي', en: 'BYD', models: M('F3:s|Seal:s|Dolphin:h|Atto 3:u|Song Plus:u') },
  { id: 'changan', ar: 'شانجان', en: 'Changan', models: M('Alsvin:s|Eado:s|CS35:u|CS55:u|CS75:u|UNI-K:u|UNI-T:u') },
  { id: 'chery', ar: 'شيري', en: 'Chery', models: M('Arrizo 5:s|Arrizo 6:s|Tiggo 2:u|Tiggo 3:u|Tiggo 4:u|Tiggo 7:u|Tiggo 8:u') },
  { id: 'citroen', ar: 'ستروين', en: 'Citroën', models: M('C-Elysée:s|C3:h|C4:h|C5 Aircross:u') },
  { id: 'cupra', ar: 'كوبرا', en: 'Cupra', models: M('Leon:h|Born:h|Formentor:u|Ateca:u') },
  { id: 'daewoo', ar: 'دايو', en: 'Daewoo', models: M('Lanos:s|Nubira:s|Leganza:s|Matiz:h') },
  { id: 'fiat', ar: 'فيات', en: 'Fiat', models: M('Tipo:s|128:s|131:s|Punto:h|500:h|500X:u') },
  { id: 'ford', ar: 'فورد', en: 'Ford', models: M('Focus:s|Fusion:s|Mondeo:s|Fiesta:h|EcoSport:u|Kuga:u|Territory:u|Explorer:u|Ranger:p') },
  { id: 'geely', ar: 'جيلي', en: 'Geely', models: M('Emgrand:s|Coolray:u|Tugella:u|Monjaro:u') },
  { id: 'haval', ar: 'هافال', en: 'Haval', models: M('Jolion:u|H6:u|Dargo:u') },
  { id: 'honda', ar: 'هوندا', en: 'Honda', models: M('City:s|Civic:s|Accord:s|Jazz:h|HR-V:u|CR-V:u') },
  { id: 'isuzu', ar: 'إيسوزو', en: 'Isuzu', models: M('D-Max:p') },
  { id: 'jaguar', ar: 'جاجوار', en: 'Jaguar', models: M('XE:s|XF:s|E-Pace:u|F-Pace:u') },
  { id: 'jeep', ar: 'جيب', en: 'Jeep', models: M('Renegade:u|Compass:u|Cherokee:u|Grand Cherokee:u|Wrangler:u') },
  { id: 'jetour', ar: 'جيتور', en: 'Jetour', models: M('Dashing:u|X70:u|X90:u') },
  { id: 'lada', ar: 'لادا', en: 'Lada', models: M('Granta:s|Vesta:s|2107:s|Niva:u') },
  { id: 'landrover', ar: 'لاند روفر', en: 'Land Rover', models: M('Range Rover:u|Range Rover Sport:u|Range Rover Velar:u|Range Rover Evoque:u|Discovery:u|Discovery Sport:u|Defender:u') },
  { id: 'lexus', ar: 'لكزس', en: 'Lexus', models: M('IS:s|ES:s|LS:s|UX:u|NX:u|RX:u|LX:u') },
  { id: 'mazda', ar: 'مازدا', en: 'Mazda', models: M('Mazda 2:h|Mazda 3:s|Mazda 6:s|CX-3:u|CX-30:u|CX-5:u|CX-9:u') },
  { id: 'mercedes', ar: 'مرسيدس', en: 'Mercedes-Benz', models: M('A-Class:h|C-Class:s|E-Class:s|S-Class:s|CLA:s|GLA:u|GLB:u|GLC:u|GLE:u|GLS:u|G-Class:u') },
  { id: 'mini', ar: 'ميني', en: 'Mini', models: M('Cooper:h|Countryman:u') },
  { id: 'mitsubishi', ar: 'ميتسوبيشي', en: 'Mitsubishi', models: M('Lancer:s|Attrage:s|Mirage:h|Xpander:u|ASX:u|Eclipse Cross:u|Outlander:u|Pajero:u') },
  { id: 'opel', ar: 'أوبل', en: 'Opel', models: M('Vectra:s|Insignia:s|Astra:h|Corsa:h|Mokka:u|Crossland:u|Grandland:u') },
  { id: 'peugeot', ar: 'بيجو', en: 'Peugeot', models: M('301:s|408:s|508:s|208:h|308:h|2008:u|3008:u|5008:u') },
  { id: 'porsche', ar: 'بورشه', en: 'Porsche', models: M('911:s|Panamera:s|Taycan:s|Macan:u|Cayenne:u') },
  { id: 'proton', ar: 'بروتون', en: 'Proton', models: M('Saga:s|Persona:s|X50:u|X70:u') },
  { id: 'seat', ar: 'سيات', en: 'Seat', models: M('Ibiza:h|Leon:h|Arona:u|Ateca:u|Tarraco:u') },
  { id: 'subaru', ar: 'سوبارو', en: 'Subaru', models: M('Impreza:s|XV:u|Forester:u|Outback:u') },
  { id: 'suzuki', ar: 'سوزوكي', en: 'Suzuki', models: M('Ciaz:s|Dzire:s|Swift:h|Alto:h|Celerio:h|S-Presso:h|Ertiga:u|Vitara:u') },
  { id: 'tesla', ar: 'تسلا', en: 'Tesla', models: M('Model 3:s|Model S:s|Model Y:u|Model X:u') },
  { id: 'volkswagen', ar: 'فولكس فاجن', en: 'Volkswagen', models: M('Jetta:s|Passat:s|Polo:h|Golf:h|T-Roc:u|Tiguan:u|Touareg:u') },
  { id: 'volvo', ar: 'فولفو', en: 'Volvo', models: M('S60:s|S90:s|XC40:u|XC60:u|XC90:u') }
];

export const COLORS = [
  { id: "white", hex: "#E9ECEF", ar: "أبيض", en: "White" },
  { id: "silver", hex: "#B8BEC6", ar: "فضي", en: "Silver" },
  { id: "grey", hex: "#6B7380", ar: "رمادي", en: "Grey" },
  { id: "black", hex: "#1E2126", ar: "أسود", en: "Black" },
  { id: "red", hex: "#B3262E", ar: "أحمر", en: "Red" },
  { id: "blue", hex: "#2C5DA8", ar: "أزرق", en: "Blue" },
] as const;

/** Folds the Arabic letter forms people type interchangeably, so a search finds either. */
export const norm = (s: string) =>
  s.toLowerCase().replace(/[أإآ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي").replace(/[\s-]/g, "");

export function years(): number[] {
  const out: number[] = [];
  for (let y = new Date().getFullYear() + 1; y >= 1995; y--) out.push(y);
  return out;
}
