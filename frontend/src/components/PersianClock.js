import React, { useState, useEffect } from 'react';
import { Card, CardContent } from './ui/card';
import { getCurrentPersianTime, getCurrentJalaliDate, toPersianNumber } from '../utils/persianCalendar';

const PersianClock = () => {
  const [time, setTime] = useState(getCurrentPersianTime());
  const [date, setDate] = useState(getCurrentJalaliDate());

  useEffect(() => {
    const interval = setInterval(() => {
      setTime(getCurrentPersianTime());
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  return (
    <Card className="bg-gradient-to-br from-primary to-primary/80 text-primary-foreground" data-testid="persian-clock">
      <CardContent className="p-6 text-center">
        <div className="text-5xl font-bold tracking-wider mb-2 display-font" dir="ltr">
          {time.hours}:{time.minutes}:{time.seconds}
        </div>
        <div className="text-lg opacity-90">
          {date.weekdayName}، {toPersianNumber(date.day)} {date.monthName} {toPersianNumber(date.year)}
        </div>
      </CardContent>
    </Card>
  );
};

export default PersianClock;
