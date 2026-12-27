/**
 * Requests to the reporting desk. Every new request gets one promised date, and every hand-over is counted.
 */
public with sharing class ReportRequests {
    private static final Integer AT_THE_LATEST = 5;

    /** The date that was asked for when it is possible, the next working day when it was too early, five working days at the latest. */
    public static void promiseADate(List<Case> requests) {
        WorkingDays days = new WorkingDays(Date.today(), 30);
        Date earliest = days.after(Date.today(), 1);
        Date latest = days.after(Date.today(), AT_THE_LATEST);
        for (Case request : requests) {
            if (request.Report_Subject__c == null) {
                continue;
            }
            Date wish = request.Needed_By__c == null ? latest : request.Needed_By__c;
            request.Due_Date__c = wish < earliest ? earliest : (wish > latest ? latest : wish);
        }
    }

    /** Counts only changes from one person or queue to another. */
    public static void countHandOvers(List<Case> requests, Map<Id, Case> before) {
        for (Case request : requests) {
            if (request.Report_Subject__c != null && request.OwnerId != before.get(request.Id).OwnerId) {
                request.Hand_Overs__c = (request.Hand_Overs__c == null ? 0 : request.Hand_Overs__c) + 1;
            }
        }
    }
}
