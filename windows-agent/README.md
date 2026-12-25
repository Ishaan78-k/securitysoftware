# SecureExam Windows Monitoring Agent

The Windows agent is a separate C#/.NET application and is not simulated by the browser preview. It must only monitor during an authorised, disclosed examination session.

Planned modules: enrollment, session linking, heartbeat, durable event queue, USB storage insertion/removal, configured application observation, focus changes, reconnection, logging, and uninstallation.

The agent must not implement covert persistence, arbitrary keylogging, screen recording, security-software disabling, or anti-removal behavior. Universal browser-tab inspection and unmanaged laptop lockdown are unsupported unless a controlled browser or managed-device policy provides it. Implementation and Windows 10/11 testing belong to a later verified stage.
