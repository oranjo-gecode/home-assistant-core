Feature: Forgotten Appliance Alert — 4.1
  As a caregiver
  I want to be alerted when the kitchen appliance has been on for too long
  So that I can help the elder before a fire or safety hazard occurs

  Background:
    Given the forgotten appliance automation is loaded with auto-off disabled
    And the outlet is off

  Scenario: Appliance turned off before 2-hour threshold — no alert fires
    Given the outlet turns on
    When 1 hour and 55 minutes pass
    And the outlet turns off
    Then no notification is sent
    And the warning light is never turned on

  Scenario: Appliance left on for 2 hours — orange flash and notification fire
    Given the outlet turns on
    When 2 hours pass
    Then the warning light flashes orange 3 times
    And a forgotten appliance notification is sent to the caregiver
    And the notification title contains "Electrodoméstico encendido"

  Scenario: Outlet cycles off and on — mode restart resets the 2-hour timer
    Given the outlet turns on
    When 1 hour and 30 minutes pass
    And the outlet turns off
    And the outlet turns on again
    Then no notification is sent yet
    When 2 more hours pass
    Then a forgotten appliance notification is sent to the caregiver

  Scenario: Auto-off disabled — urgent notification after second threshold, outlet stays on
    Given the outlet turns on
    When 2 hours pass
    Then a forgotten appliance notification is sent to the caregiver
    When 2 more hours pass with the outlet still on
    Then an urgent notification is sent to the caregiver
    And the notification title contains "URGENTE"
    And switch.turn_off is never called for the outlet

  Scenario: Auto-off enabled — outlet is turned off after second threshold
    Given the forgotten appliance automation is loaded with auto-off enabled
    And the outlet turns on
    When 2 hours pass
    Then a forgotten appliance notification is sent to the caregiver
    When 2 more hours pass with the outlet still on
    Then the auto-off notification is sent to the caregiver
    And the notification title contains "Auto-apagado activado"
    And switch.turn_off is called for the outlet

  Scenario: New outlet cycle after first alert sends exactly one additional notification
    Given the outlet turns on
    When 2 hours pass
    Then a forgotten appliance notification is sent to the caregiver
    When the outlet turns off and immediately turns on again
    And 2 more hours pass
    Then exactly 2 notifications have been sent in total
