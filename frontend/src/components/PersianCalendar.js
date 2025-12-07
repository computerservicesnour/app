import React, { useState, useEffect } from 'react';
import { ChevronRight, ChevronLeft } from 'lucide-react';
import { Button } from './ui/button';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import {
  persianMonths,
  persianWeekdaysShort,
  generateCalendarDays,
  getCurrentJalaliDate,
  toPersianNumber
} from '../utils/persianCalendar';

const PersianCalendar = ({ onDateSelect, selectedDate, showHolidays = true }) => {
  const current = getCurrentJalaliDate();
  const [year, setYear] = useState(current.year);
  const [month, setMonth] = useState(current.month);
  const [days, setDays] = useState([]);

  useEffect(() => {
    setDays(generateCalendarDays(year, month));
  }, [year, month]);

  const goToPrevMonth = () => {
    if (month === 1) {
      setMonth(12);
      setYear(year - 1);
    } else {
      setMonth(month - 1);
    }
  };

  const goToNextMonth = () => {
    if (month === 12) {
      setMonth(1);
      setYear(year + 1);
    } else {
      setMonth(month + 1);
    }
  };

  const handleDateClick = (day) => {
    if (day.date && onDateSelect) {
      onDateSelect(day.date);
    }
  };

  const isToday = (dateStr) => {
    return dateStr === `${current.year}-${current.month.toString().padStart(2, '0')}-${current.day.toString().padStart(2, '0')}`;
  };

  return (
    <Card className="w-full" data-testid="persian-calendar">
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <Button variant="ghost" size="icon" onClick={goToNextMonth} data-testid="cal-next-month">
            <ChevronRight className="w-5 h-5" />
          </Button>
          <CardTitle className="text-lg display-font">
            {persianMonths[month - 1]} {toPersianNumber(year)}
          </CardTitle>
          <Button variant="ghost" size="icon" onClick={goToPrevMonth} data-testid="cal-prev-month">
            <ChevronLeft className="w-5 h-5" />
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        {/* Weekday headers */}
        <div className="grid grid-cols-7 gap-1 mb-2">
          {persianWeekdaysShort.map((day, i) => (
            <div
              key={i}
              className={`text-center text-sm font-medium py-2 ${
                i === 6 ? 'text-destructive' : 'text-muted-foreground'
              }`}
            >
              {day}
            </div>
          ))}
        </div>

        {/* Calendar days */}
        <div className="grid grid-cols-7 gap-1">
          {days.map((day, i) => (
            <div
              key={i}
              onClick={() => day.day && handleDateClick(day)}
              className={`
                calendar-day text-sm
                ${!day.day ? 'invisible' : 'cursor-pointer'}
                ${day.isFriday || day.isHoliday ? 'text-destructive' : ''}
                ${isToday(day.date) ? 'today' : ''}
                ${selectedDate === day.date ? 'selected' : ''}
              `}
              title={day.holidayName || ''}
              data-testid={day.date ? `cal-day-${day.day}` : undefined}
            >
              {day.day && toPersianNumber(day.day)}
            </div>
          ))}
        </div>

        {/* Holiday indicator */}
        {showHolidays && (
          <div className="mt-4 pt-4 border-t border-border">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <div className="w-3 h-3 rounded-full bg-destructive" />
              <span>تعطیل رسمی</span>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default PersianCalendar;
