"""Column guide for synthetic JSON and CSV inputs in this demonstration."""

FIELDS = {
    "timestamps": "AuditBeginTime AuditEndTime",
    "systemInfo": "OSName SerialNumber PrimaryIP LicenseStatus",
    "Status": "RDPStatus FirewallPublicProfile FirewallPrivateProfile FirewallDomainProfile USBStorStatus",
    "localUsers": "Username Enabled",
    "localAdmins": "Name",
    "InstalledPrograms": "ProgramName",
    "Interfaces": "InterfaceName State AdminState",
    "PortableDevices": "DeviceName FriendlyName lastWriteTimeAsPerReg",
    "portabledevices2": "DeviceName FriendlyName lastWriteTimeAsPerReg",
    "ServiceStatus": "ServiceName InitialStatus",
    "LastUpdate": "InstalledOn",
    "ErrorMessages": "FunctionName",
    "AutoPlay": "Status",
    "SharedFolders": "ShareName EveryoneAccess",
    "PasswordPolicy": "PolicyName PolicyValue",
    "currentUser": "Username",
    "NetAdapters": "Name",
    "EstablishedConnections": "State",
    "OpenPorts": "Port",
    "ConnectedShares": "ShareName",
    "RunningProcesses": "Name",
    "StartUpPrograms": "Name",
    "scheduledtasks": "TaskName",
    "AppliedGPO": "Name",
    "functionmap": "FunctionName",
}
SECTIONS = {
    k: ["Hostname", "auditTimestamp", "ErrorMessage", *names.split()]
    for k, names in FIELDS.items()
}
