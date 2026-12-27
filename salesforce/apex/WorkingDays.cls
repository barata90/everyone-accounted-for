/**
 * Working days for the reporting desk. Saturdays, Sundays and the holidays of the organisation do not count.
 */
public with sharing class WorkingDays {
    private static final Date A_SUNDAY = Date.newInstance(2023, 1, 1);
    private final Set<Date> free = new Set<Date>();

    public WorkingDays(Date start, Integer span) {
        Date last = start.addDays(span);
        // system mode: every colleague may use the promise, also without the right to see the setup of the organisation
        for (Holiday h : [SELECT ActivityDate FROM Holiday WHERE ActivityDate >= :start AND ActivityDate <= :last WITH SYSTEM_MODE]) {
            free.add(h.ActivityDate);
        }
    }

    public Boolean isWorkingDay(Date day) {
        Integer weekday = Math.mod(A_SUNDAY.daysBetween(day), 7);
        return weekday != 0 && weekday != 6 && !free.contains(day);
    }

    /** The working day that comes the given number of working days after the start. */
    public Date after(Date start, Integer count) {
        Date day = start;
        while (count > 0) {
            day = day.addDays(1);
            if (isWorkingDay(day)) {
                count--;
            }
        }
        return day;
    }
}
