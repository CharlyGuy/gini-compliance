module GiniFront.Domain

/// Le domaine GINI encodé dans le système de types.
/// Ajouter une cause ici FORCE (à la compilation) la mise à jour de
/// chaque écran, badge et playbook : aucun cas ne peut être oublié.
type RootCause =
    | Excepted
    | NotMonitored
    | WrongIp
    | StatusDesync
    | SnmpMisconfig
    | MultiDesalign
    | Unknown
    | Compliant

module RootCause =
    let parse (s: string) : RootCause =
        match s.Trim().ToUpperInvariant() with
        | "EXCEPTED" -> Excepted
        | "NOT_MONITORED" -> NotMonitored
        | "WRONG_IP" -> WrongIp
        | "STATUS_DESYNC" -> StatusDesync
        | "SNMP_MISCONFIG" -> SnmpMisconfig
        | "MULTI_DESALIGN" -> MultiDesalign
        | "COMPLIANT" -> Compliant
        | _ -> Unknown

    /// Matching EXHAUSTIF : le compilateur refuse un cas manquant.
    let label = function
        | Excepted -> "Exception"
        | NotMonitored -> "Non monitoré"
        | WrongIp -> "IP erronée"
        | StatusDesync -> "Statut désynchronisé"
        | SnmpMisconfig -> "SNMP mal configuré"
        | MultiDesalign -> "Désalignement multi-SI"
        | Unknown -> "À investiguer"
        | Compliant -> "Compliant"

    let color = function
        | Compliant -> "#4caf7d"
        | Excepted -> "#8b95a1"
        | NotMonitored | WrongIp -> "#e05d5d"
        | StatusDesync | MultiDesalign -> "#e8b23e"
        | SnmpMisconfig -> "#d98cff"
        | Unknown -> "#ff7900"

    let apiValue = function
        | Excepted -> "EXCEPTED" | NotMonitored -> "NOT_MONITORED"
        | WrongIp -> "WRONG_IP" | StatusDesync -> "STATUS_DESYNC"
        | SnmpMisconfig -> "SNMP_MISCONFIG" | MultiDesalign -> "MULTI_DESALIGN"
        | Unknown -> "UNKNOWN" | Compliant -> "COMPLIANT"

    /// Les filtres proposés aux CSM (ordre = priorité opérationnelle)
    let actionable =
        [ WrongIp; SnmpMisconfig; NotMonitored; StatusDesync
          MultiDesalign; Unknown; Excepted ]

type Device =
    { RouterName: string
      Customer: string
      Country: string
      Cause: RootCause
      Confidence: string
      Stage: string
      AnomalyScore: float option }

type Diagnosis =
    { Device: Device
      Evidence: string
      Recommendation: string }

type Summary =
    { TotalDevices: int
      Compliant: int
      Excepted: int
      ComplianceRateScope: float
      Target: float
      Breakdown: (RootCause * int) list }
