trigger ReportRequestTrigger on Case (before insert, before update) {
    if (Trigger.isInsert) {
        ReportRequests.promiseADate(Trigger.new);
    } else {
        ReportRequests.countHandOvers(Trigger.new, Trigger.oldMap);
    }
}
