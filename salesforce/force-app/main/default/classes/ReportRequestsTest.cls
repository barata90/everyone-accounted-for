/**
 * What the desk promises, written as tests. Each name says what must be true.
 */
@IsTest
private class ReportRequestsTest {
    private static Case request(Date neededBy) {
        return new Case(
            Subject = 'Headcount of engineers',
            Report_Subject__c = 'Headcount',
            For_Whom__c = 'Head of engineering',
            Decision__c = 'How many people to hire',
            As_Of__c = 'October 2026',
            People_Group__c = 'Engineers in all units',
            Needed_By__c = neededBy
        );
    }

    private static Date promised(Id requestId) {
        return [SELECT Due_Date__c FROM Case WHERE Id = :requestId].Due_Date__c;
    }

    @IsTest
    static void weekendsAndHolidaysDoNotCount() {
        insert new Holiday(Name = 'A free Wednesday', ActivityDate = Date.newInstance(2027, 1, 6), IsAllDay = true);
        WorkingDays days = new WorkingDays(Date.newInstance(2027, 1, 4), 30);
        Assert.areEqual(Date.newInstance(2027, 1, 5), days.after(Date.newInstance(2027, 1, 4), 1), 'Tuesday follows Monday');
        Assert.areEqual(Date.newInstance(2027, 1, 7), days.after(Date.newInstance(2027, 1, 4), 2), 'The holiday is skipped');
        Assert.areEqual(Date.newInstance(2027, 1, 11), days.after(Date.newInstance(2027, 1, 8), 1), 'Monday follows Friday');
    }

    @IsTest
    static void aWishThatIsTooEarlyGetsTheNextWorkingDay() {
        Case c = request(Date.today().addDays(-3));
        insert c;
        Assert.areEqual(new WorkingDays(Date.today(), 30).after(Date.today(), 1), promised(c.Id));
    }

    @IsTest
    static void nobodyWaitsLongerThanFiveWorkingDays() {
        Case c = request(Date.today().addDays(60));
        insert c;
        Assert.areEqual(new WorkingDays(Date.today(), 30).after(Date.today(), 5), promised(c.Id));
    }

    @IsTest
    static void workStartsOnlyWithAllFiveFacts() {
        Case c = request(Date.today().addDays(7));
        c.Decision__c = null;
        insert c;
        c.Status = 'Working';
        Database.SaveResult answer = Database.update(c, false);
        Assert.isFalse(answer.isSuccess(), 'A request without a decision must not be started');
        Assert.isTrue(answer.getErrors()[0].getMessage().contains('Ask the requester once'));
    }

    @IsTest
    static void theSecondHandOverNeedsAReason() {
        Case c = request(Date.today().addDays(7));
        insert c;
        Id queueId = [SELECT Id FROM Group WHERE Type = 'Queue' AND DeveloperName = 'Reporting_Desk'].Id;
        Id me = UserInfo.getUserId();
        c.OwnerId = queueId;
        update c;
        c.OwnerId = me;
        Assert.isFalse(Database.update(c, false).isSuccess(), 'No reason was given');
        c.Hand_Over_Reason__c = 'The question was about pay, not about headcount';
        update c;
        Assert.areEqual(2, [SELECT Hand_Overs__c FROM Case WHERE Id = :c.Id].Hand_Overs__c);
    }

    @IsTest
    static void otherCasesAreLeftAlone() {
        Case c = new Case(Subject = 'The printer is empty');
        insert c;
        Assert.isNull(promised(c.Id));
    }
}
