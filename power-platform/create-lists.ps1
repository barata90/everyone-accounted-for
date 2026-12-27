# Creates the SharePoint lists of this solution. Written from lists.yml by build.py.
# Needs the module PnP.PowerShell and the right to create lists on the site.
param([Parameter(Mandatory)][string]$SiteUrl, [Parameter(Mandatory)][string]$ClientId)
Connect-PnPOnline -Url $SiteUrl -ClientId $ClientId -Interactive

# One line for every request. The form writes it, the flow completes it
if (-not (Get-PnPList -Identity "Report requests" -ErrorAction SilentlyContinue)) { New-PnPList -Title "Report requests" -Template GenericList | Out-Null }
Add-PnPField -List "Report requests" -DisplayName "Subject" -InternalName "Subject" -Type Choice -Choices "Headcount", "Joiners and leavers", "Pay", "Learning", "Talent", "Hiring", "Data correction", "Something else" -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Report requests" -DisplayName "ForWhom" -InternalName "ForWhom" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Report requests" -DisplayName "Decision" -InternalName "Decision" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Report requests" -DisplayName "AsOf" -InternalName "AsOf" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Report requests" -DisplayName "Group" -InternalName "Group" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Report requests" -DisplayName "NeededBy" -InternalName "NeededBy" -Type DateTime -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Report requests" -DisplayName "SinglePeople" -InternalName "SinglePeople" -Type Boolean -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Report requests" -DisplayName "Email" -InternalName "Email" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Report requests" -DisplayName "Owner" -InternalName "Owner" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Report requests" -DisplayName "Due" -InternalName "Due" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Report requests" -DisplayName "Status" -InternalName "Status" -Type Choice -Choices "New", "Waiting for the requester", "In work", "Offered groups instead", "Answered" -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null

# One line for every subject. This list ends the search for the right colleague
if (-not (Get-PnPList -Identity "Who knows what" -ErrorAction SilentlyContinue)) { New-PnPList -Title "Who knows what" -Template GenericList | Out-Null }
Add-PnPField -List "Who knows what" -DisplayName "Owner" -InternalName "Owner" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Who knows what" -DisplayName "Deputy" -InternalName "Deputy" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Who knows what" -DisplayName "AwayUntil" -InternalName "AwayUntil" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Who knows what" -DisplayName "Guide" -InternalName "Guide" -Type URL -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null

# One line a month, from the calendar page of this project
if (-not (Get-PnPList -Identity "Reporting days" -ErrorAction SilentlyContinue)) { New-PnPList -Title "Reporting days" -Template GenericList | Out-Null }
Add-PnPField -List "Reporting days" -DisplayName "Status" -InternalName "Status" -Type Choice -Choices "Planned", "Sent", "Not sent" -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Reporting days" -DisplayName "Decision" -InternalName "Decision" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Reporting days" -DisplayName "DecidedBy" -InternalName "DecidedBy" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Reporting days" -DisplayName "Comment" -InternalName "Comment" -Type Note -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null

# Who to ask in every unit
if (-not (Get-PnPList -Identity "Units" -ErrorAction SilentlyContinue)) { New-PnPList -Title "Units" -Template GenericList | Out-Null }
Add-PnPField -List "Units" -DisplayName "Contact" -InternalName "Contact" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null

# What was asked, and what came back
if (-not (Get-PnPList -Identity "Questions to units" -ErrorAction SilentlyContinue)) { New-PnPList -Title "Questions to units" -Template GenericList | Out-Null }
Add-PnPField -List "Questions to units" -DisplayName "Month" -InternalName "Month" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Questions to units" -DisplayName "People" -InternalName "People" -Type Number -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Questions to units" -DisplayName "Status" -InternalName "Status" -Type Choice -Choices "Asked", "Answered", "Corrected" -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
Add-PnPField -List "Questions to units" -DisplayName "Answer" -InternalName "Answer" -Type Note -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null

# Days on which the desk is closed, from the calendar page of this project
if (-not (Get-PnPList -Identity "Holidays" -ErrorAction SilentlyContinue)) { New-PnPList -Title "Holidays" -Template GenericList | Out-Null }
Add-PnPField -List "Holidays" -DisplayName "Name" -InternalName "Name" -Type Text -AddToDefaultView -ErrorAction SilentlyContinue | Out-Null
