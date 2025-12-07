import moment from 'jalali-moment';

// Persian months names
export const persianMonths = [
  'فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
  'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند'
];

// Persian weekdays
export const persianWeekdays = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنج‌شنبه', 'جمعه'];
export const persianWeekdaysShort = ['ش', 'ی', 'د', 'س', 'چ', 'پ', 'ج'];

// Persian holidays 1404 with names
export const persianHolidays1404 = {
  '1404-01-01': 'عید نوروز',
  '1404-01-02': 'عید نوروز',
  '1404-01-03': 'عید نوروز',
  '1404-01-04': 'عید نوروز',
  '1404-01-12': 'روز جمهوری اسلامی',
  '1404-01-13': 'روز طبیعت',
  '1404-02-02': 'ولادت امام مهدی (عج)',
  '1404-02-14': 'رحلت امام خمینی (ره)',
  '1404-02-15': 'قیام 15 خرداد',
  '1404-03-14': 'رحلت امام خمینی (ره)',
  '1404-03-15': 'قیام 15 خرداد',
  '1404-04-07': 'شهادت امام علی (ع)',
  '1404-06-04': 'عید فطر',
  '1404-06-13': 'شهادت امام جعفر صادق (ع)',
  '1404-06-23': 'عید قربان',
  '1404-08-08': 'تاسوعای حسینی',
  '1404-08-09': 'عاشورای حسینی',
  '1404-08-17': 'اربعین حسینی',
  '1404-08-28': 'رحلت رسول اکرم (ص)',
  '1404-09-09': 'شهادت امام رضا (ع)',
  '1404-10-05': 'شهادت امام حسن عسکری (ع)',
  '1404-11-22': 'پیروزی انقلاب اسلامی',
  '1404-12-29': 'روز ملی شدن صنعت نفت'
};

// Convert Persian number to English
export const toEnglishNumber = (num) => {
  const persianNums = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];
  return String(num).replace(/[\u06f0-\u06f9]/g, (d) => persianNums.indexOf(d));
};

// Convert English number to Persian
export const toPersianNumber = (num) => {
  const persianNums = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];
  return String(num).replace(/[0-9]/g, (d) => persianNums[parseInt(d)]);
};

// Get current Jalali date
export const getCurrentJalaliDate = () => {
  const m = moment().locale('fa');
  return {
    year: parseInt(m.format('jYYYY')),
    month: parseInt(m.format('jM')),
    day: parseInt(m.format('jD')),
    formatted: m.format('jYYYY/jMM/jDD'),
    dayOfWeek: m.day(),
    monthName: persianMonths[parseInt(m.format('jM')) - 1],
    weekdayName: persianWeekdays[(m.day() + 1) % 7]
  };
};

// Get current time in Persian format
export const getCurrentPersianTime = () => {
  const now = new Date();
  const hours = now.getHours();
  const minutes = now.getMinutes();
  const seconds = now.getSeconds();
  
  return {
    hours: toPersianNumber(hours.toString().padStart(2, '0')),
    minutes: toPersianNumber(minutes.toString().padStart(2, '0')),
    seconds: toPersianNumber(seconds.toString().padStart(2, '0')),
    formatted: `${toPersianNumber(hours.toString().padStart(2, '0'))}:${toPersianNumber(minutes.toString().padStart(2, '0'))}:${toPersianNumber(seconds.toString().padStart(2, '0'))}`
  };
};

// Format Jalali date string
export const formatJalaliDate = (dateStr) => {
  if (!dateStr) return '';
  try {
    const [year, month, day] = dateStr.split('-').map(Number);
    return `${toPersianNumber(day)} ${persianMonths[month - 1]} ${toPersianNumber(year)}`;
  } catch {
    return dateStr;
  }
};

// Get days in a Jalali month
export const getDaysInJalaliMonth = (year, month) => {
  if (month <= 6) return 31;
  if (month <= 11) return 30;
  // Esfand
  const m = moment(`${year}-12-01`, 'jYYYY-jMM-jDD');
  return m.jIsLeapYear() ? 30 : 29;
};

// Generate calendar days for a month
export const generateCalendarDays = (year, month) => {
  const daysInMonth = getDaysInJalaliMonth(year, month);
  const firstDayStr = `${year}-${month.toString().padStart(2, '0')}-01`;
  const firstDayMoment = moment(firstDayStr, 'jYYYY-jMM-jDD');
  const firstDayOfWeek = (firstDayMoment.day() + 1) % 7; // Saturday = 0
  
  const days = [];
  
  // Empty cells for days before the 1st
  for (let i = 0; i < firstDayOfWeek; i++) {
    days.push({ day: null, date: null });
  }
  
  // Days of the month
  for (let day = 1; day <= daysInMonth; day++) {
    const dateStr = `${year}-${month.toString().padStart(2, '0')}-${day.toString().padStart(2, '0')}`;
    const dayMoment = moment(dateStr, 'jYYYY-jMM-jDD');
    const isFriday = dayMoment.day() === 5;
    const isHoliday = persianHolidays1404[dateStr] !== undefined;
    
    days.push({
      day,
      date: dateStr,
      isFriday,
      isHoliday,
      holidayName: persianHolidays1404[dateStr] || null,
      dayOfWeek: (dayMoment.day() + 1) % 7
    });
  }
  
  return days;
};

// Check if a date is a holiday or Friday
export const isHolidayOrFriday = (dateStr) => {
  if (!dateStr) return false;
  const isHoliday = persianHolidays1404[dateStr] !== undefined;
  const dayMoment = moment(dateStr, 'jYYYY-jMM-jDD');
  const isFriday = dayMoment.day() === 5;
  return isHoliday || isFriday;
};

// Format currency in Rial
export const formatRial = (amount) => {
  if (amount === null || amount === undefined) return '۰';
  const formatted = Math.abs(amount).toLocaleString('fa-IR');
  return amount < 0 ? `(${formatted})` : formatted;
};

// Format currency in Toman
export const formatToman = (amount) => {
  if (amount === null || amount === undefined) return '۰';
  const toman = Math.floor(Math.abs(amount) / 10);
  const formatted = toman.toLocaleString('fa-IR');
  return amount < 0 ? `(${formatted})` : formatted;
};
