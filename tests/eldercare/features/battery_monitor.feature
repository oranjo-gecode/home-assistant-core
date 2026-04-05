Feature: Battery Monitor — 1.3
  As a caregiver
  I want to receive a notification when the safety sensor battery is low
  So that I can replace it before the elder loses fall-detection coverage

  Background:
    Given the battery monitor automation is loaded
    And the battery sensor is at 50 percent

  Scenario: Low battery triggers a caregiver notification
    When the battery sensor drops to 15 percent
    Then a low battery notification is sent to the caregiver
    And the notification title contains "Batería baja"
    And no critical notification is sent

  Scenario: Critical battery triggers notification and yellow light pulse
    When the battery sensor drops to 3 percent
    Then a low battery notification is sent to the caregiver
    And an urgent critical battery notification is sent to the caregiver
    And the warning light pulses yellow 4 times

  Scenario: Battery at exactly the low threshold boundary does not trigger
    When the battery sensor is at exactly 20 percent
    Then no notification is sent

  Scenario: Critical battery with no warning light configured sends notification only
    Given the battery monitor automation is loaded without a warning light
    When the battery sensor drops to 3 percent
    Then an urgent critical battery notification is sent to the caregiver
    And the warning light is never turned on

  Scenario: Automation fires at most once per day
    Given the automation has already fired today
    When the battery sensor drops to 15 percent
    Then no notification is sent

  Scenario: Automation fires again after the daily throttle resets
    Given the automation last triggered yesterday
    When the battery sensor drops to 15 percent
    Then a low battery notification is sent to the caregiver
