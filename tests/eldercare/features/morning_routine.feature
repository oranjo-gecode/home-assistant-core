Feature: Morning Routine Confirmation — 2.2
  As a caregiver
  I want to know if the elder has not activated the kitchen appliance by check time
  So that I can follow up if something is wrong

  Background:
    Given the morning routine automation is loaded
    And the outlet last changed state before midnight

  Scenario: Outlet used before check time — condition fails, no trigger
    Given the outlet changed state at 08:30 today
    When the check time of 09:00 arrives
    Then no notification is sent
    And the reminder light is not turned on

  Scenario: Elder activates outlet during the first wait window — no notification
    When the check time of 09:00 arrives
    Then the reminder light turns on with warm white color
    When the elder activates the outlet within 30 minutes
    Then no notification is sent to the caregiver
    And the reminder light is turned off

  Scenario: No activity after first 30 minutes — first-tier notification fires
    When the check time of 09:00 arrives
    And 30 minutes pass with no outlet activity
    Then the first caregiver notification is sent
    And the notification title contains "Revisión matutina"

  Scenario: No activity after full 60 minutes — urgent notification fires
    When the check time of 09:00 arrives
    And 30 minutes pass with no outlet activity
    And 30 more minutes pass with no outlet activity
    Then the urgent caregiver notification is sent
    And the notification title contains "ATENCIÓN"
    And the reminder light is turned off after the sequence

  Scenario: Elder activates outlet between first and second wait windows
    When the check time of 09:00 arrives
    And 30 minutes pass with no outlet activity
    Then the first caregiver notification is sent
    When the elder activates the outlet within the second 30 minute window
    Then no urgent notification is sent
    And the reminder light is turned off

  Scenario: Outlet already used today — condition blocks trigger at check time
    Given the outlet changed state at 07:00 today
    When the check time of 09:00 arrives
    Then no notification is sent
    And the reminder light is not turned on
