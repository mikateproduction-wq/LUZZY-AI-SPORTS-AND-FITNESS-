import type { LanguageCode } from '@/constants/i18n';
import type { ReminderKind } from '@/lib/reminderPlanner';

export type PluralCategory = 'zero' | 'one' | 'two' | 'few' | 'many' | 'other';

type Plural = Partial<Record<PluralCategory, string>> & { other: string };

interface ReminderCopy {
  title: string;
  start: string;
  resume: string;
  streak: Plural;
}

export const NOTIFICATION_COPY: Record<LanguageCode, ReminderCopy> = {
  fr: {
    title: "C'est l'heure de ta séance",
    start: 'Une séance de 10 minutes suffit pour lancer ta série.',
    resume: 'Ta série est en pause. Une séance de 10 minutes la relance.',
    streak: { one: 'Ta série de {days} jour compte sur toi.', other: 'Ta série de {days} jours compte sur toi.' },
  },
  en: {
    title: 'Time for your workout',
    start: 'A 10-minute session is enough to start your streak.',
    resume: 'Your streak is paused. A 10-minute session restarts it.',
    streak: { one: 'Your {days}-day streak is counting on you.', other: 'Your {days}-day streak is counting on you.' },
  },
  es: {
    title: 'Es la hora de tu entrenamiento',
    start: 'Una sesión de 10 minutos basta para empezar tu racha.',
    resume: 'Tu racha está en pausa. Una sesión de 10 minutos la reactiva.',
    streak: { one: 'Tu racha de {days} día cuenta contigo.', other: 'Tu racha de {days} días cuenta contigo.' },
  },
  pt: {
    title: 'Hora do seu treino',
    start: 'Uma sessão de 10 minutos basta para começar sua sequência.',
    resume: 'Sua sequência está em pausa. Uma sessão de 10 minutos a retoma.',
    streak: { one: 'Sua sequência de {days} dia conta com você.', other: 'Sua sequência de {days} dias conta com você.' },
  },
  zh: {
    title: '该锻炼了',
    start: '只需 10 分钟训练，就能开启你的连续记录。',
    resume: '连续记录已暂停。完成 10 分钟训练即可重新开始。',
    streak: { other: '你已连续锻炼 {days} 天，别中断。' },
  },
  ar: {
    title: 'حان وقت تمرينك',
    start: 'تكفي حصة من 10 دقائق لتبدأ سلسلتك.',
    resume: 'سلسلتك متوقفة. حصة من 10 دقائق تعيد تشغيلها.',
    streak: {
      one: 'سلسلتك من يوم واحد تعتمد عليك.',
      two: 'سلسلتك من يومين تعتمد عليك.',
      few: 'سلسلتك من {days} أيام تعتمد عليك.',
      many: 'سلسلتك من {days} يومًا تعتمد عليك.',
      other: 'سلسلتك من {days} يوم تعتمد عليك.',
    },
  },
  tr: {
    title: 'Antrenman zamanı',
    start: 'Serini başlatmak için 10 dakikalık bir antrenman yeterli.',
    resume: 'Serin duraklatıldı. 10 dakikalık bir antrenman onu yeniden başlatır.',
    streak: { other: '{days} günlük serin sana güveniyor.' },
  },
  ru: {
    title: 'Время тренировки',
    start: 'Достаточно 10 минут, чтобы начать серию.',
    resume: 'Серия прервана. 10-минутная тренировка запустит её снова.',
    streak: {
      one: 'Ваша серия — {days} день. Не прерывайте её.',
      few: 'Ваша серия — {days} дня. Не прерывайте её.',
      many: 'Ваша серия — {days} дней. Не прерывайте её.',
      other: 'Ваша серия — {days} дня. Не прерывайте её.',
    },
  },
  hi: {
    title: 'आपकी कसरत का समय',
    start: 'अपनी लय शुरू करने के लिए 10 मिनट का सत्र काफ़ी है।',
    resume: 'आपकी लय रुकी हुई है। 10 मिनट का सत्र इसे फिर शुरू कर देगा।',
    streak: { one: 'आपकी {days} दिन की लय आप पर टिकी है।', other: 'आपकी {days} दिनों की लय आप पर टिकी है।' },
  },
  sw: {
    title: 'Ni wakati wa mazoezi yako',
    start: 'Kipindi cha dakika 10 kinatosha kuanza mfululizo wako.',
    resume: 'Mfululizo wako umesimama. Kipindi cha dakika 10 kitauanzisha tena.',
    streak: { one: 'Mfululizo wako wa siku {days} unakutegemea.', other: 'Mfululizo wako wa siku {days} unakutegemea.' },
  },
  ln: {
    title: 'Ngonga ya ngalasisi ekoki',
    start: 'Ngalasisi ya miniti 10 ekoki mpo na kobanda molongo na yo.',
    resume: 'Molongo na yo etelemi. Ngalasisi ya miniti 10 ekozongisa yango.',
    streak: { one: 'Molongo na yo ya mokolo {days} etaleli yo.', other: 'Molongo na yo ya mikolo {days} etaleli yo.' },
  },
  bn: {
    title: 'আপনার ব্যায়ামের সময়',
    start: 'আপনার ধারা শুরু করতে ১০ মিনিটের একটি সেশনই যথেষ্ট।',
    resume: 'আপনার ধারা থেমে আছে। ১০ মিনিটের একটি সেশন এটি আবার চালু করবে।',
    streak: { one: 'আপনার {days} দিনের ধারা আপনার অপেক্ষায়।', other: 'আপনার {days} দিনের ধারা আপনার অপেক্ষায়।' },
  },
  de: {
    title: 'Zeit für dein Training',
    start: '10 Minuten reichen, um deine Serie zu starten.',
    resume: 'Deine Serie pausiert. Eine 10-Minuten-Einheit startet sie neu.',
    streak: { one: 'Deine Serie von {days} Tag zählt auf dich.', other: 'Deine Serie von {days} Tagen zählt auf dich.' },
  },
  vi: {
    title: 'Đến giờ tập rồi',
    start: 'Chỉ cần một buổi tập 10 phút để bắt đầu chuỗi ngày của bạn.',
    resume: 'Chuỗi ngày đang tạm dừng. Một buổi tập 10 phút sẽ khởi động lại.',
    streak: { other: 'Chuỗi {days} ngày đang chờ bạn.' },
  },
  ko: {
    title: '운동할 시간이에요',
    start: '10분 운동이면 연속 기록을 시작할 수 있어요.',
    resume: '연속 기록이 멈췄어요. 10분 운동으로 다시 시작하세요.',
    streak: { other: '{days}일 연속 기록을 이어가세요.' },
  },
  ja: {
    title: 'トレーニングの時間です',
    start: '10分のセッションで連続記録を始めましょう。',
    resume: '連続記録が止まっています。10分のセッションで再開できます。',
    streak: { other: '{days}日連続の記録が続いています。今日も続けましょう。' },
  },
};

/** Catégorie de pluriel (règles CLDR, limitées aux langues de l'application) pour un entier positif. */
export function pluralCategory(language: LanguageCode, count: number): PluralCategory {
  const mod10 = count % 10;
  const mod100 = count % 100;
  switch (language) {
    case 'ru':
      if (mod10 === 1 && mod100 !== 11) return 'one';
      if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return 'few';
      return 'many';
    case 'ar':
      if (count === 0) return 'zero';
      if (count === 1) return 'one';
      if (count === 2) return 'two';
      if (mod100 >= 3 && mod100 <= 10) return 'few';
      if (mod100 >= 11) return 'many';
      return 'other';
    case 'fr':
    case 'pt':
    case 'ln':
    case 'hi':
      return count <= 1 ? 'one' : 'other';
    case 'en':
    case 'de':
    case 'es':
    case 'sw':
    case 'bn':
      return count === 1 ? 'one' : 'other';
    default:
      return 'other';
  }
}

export function reminderText(
  language: LanguageCode,
  kind: ReminderKind,
  days: number
): { title: string; body: string } {
  const copy = NOTIFICATION_COPY[language] ?? NOTIFICATION_COPY.en;
  if (kind !== 'streak') return { title: copy.title, body: copy[kind] };
  const template = copy.streak[pluralCategory(language, days)] ?? copy.streak.other;
  return { title: copy.title, body: template.replace('{days}', String(days)) };
}
