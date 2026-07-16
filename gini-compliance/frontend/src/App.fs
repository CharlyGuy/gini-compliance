module GiniFront.App

open Elmish
open Elmish.React
open Feliz
open GiniFront.Domain
open GiniFront.Api

// ── MODEL ──────────────────────────────────────────────────────────────────
type Model =
    { Summary: Summary option
      Devices: Device list
      Filter: RootCause option
      Selected: Diagnosis option
      Error: string option
      SearchQuery: string
      PageSize: int
      CurrentPage: int
      DarkMode: bool }

type Msg =
    | SummaryLoaded of Result<Summary, string>
    | DevicesLoaded of Result<Device list, string>
    | SetFilter of RootCause option
    | SelectDevice of string
    | DiagnosisLoaded of Result<Diagnosis, string>
    | CloseDetail
    | SetSearch of string
    | SetPage of int
    | ToggleDarkMode

let init () =
    { Summary = None; Devices = []; Filter = None; Selected = None
      Error = None; SearchQuery = ""; PageSize = 20; CurrentPage = 0
      DarkMode = false },
    Cmd.batch [
        Cmd.OfPromise.perform fetchSummary () SummaryLoaded
        Cmd.OfPromise.perform fetchDevices None DevicesLoaded ]

// ── UPDATE ─────────────────────────────────────────────────────────────────
let update msg model =
    match msg with
    | SummaryLoaded (Ok s) -> { model with Summary = Some s }, Cmd.none
    | DevicesLoaded (Ok ds) -> { model with Devices = ds; CurrentPage = 0 }, Cmd.none
    | DiagnosisLoaded (Ok d) -> { model with Selected = Some d }, Cmd.none
    | SummaryLoaded (Error e) | DevicesLoaded (Error e)
    | DiagnosisLoaded (Error e) -> { model with Error = Some e }, Cmd.none
    | SetFilter f ->
        { model with Filter = f; Selected = None; SearchQuery = ""; CurrentPage = 0 },
        Cmd.OfPromise.perform fetchDevices f DevicesLoaded
    | SelectDevice id ->
        model, Cmd.OfPromise.perform fetchDiagnosis id DiagnosisLoaded
    | CloseDetail -> { model with Selected = None }, Cmd.none
    | SetSearch q -> { model with SearchQuery = q; CurrentPage = 0 }, Cmd.none
    | SetPage p -> { model with CurrentPage = p }, Cmd.none
    | ToggleDarkMode -> { model with DarkMode = not model.DarkMode }, Cmd.none

// ── VIEW ───────────────────────────────────────────────────────────────────
let private badge (cause: RootCause) =
    Html.span [
        prop.className "badge"
        prop.style [ style.backgroundColor (RootCause.color cause + "33")
                     style.color (RootCause.color cause)
                     style.border $"1px solid {RootCause.color cause}" ]
        prop.text (RootCause.label cause) ]

let private progressBar (value: float) (max: float) (color: string) =
    Html.div [
        prop.className "progress"
        prop.children [
            Html.div [
                prop.className "progress-bar"
                prop.style [
                    style.width $"{(value / max * 100.0)}%"
                    style.backgroundColor color ]
            ] ] ]

let private kpiCard (icon: string) (label: string) (value: string) (subtext: string option) =
    Html.div [
        prop.className "kpi-card"
        prop.children [
            Html.div [ prop.className "icon"; prop.text icon ]
            Html.div [ prop.className "content"; prop.children [
                Html.div [ prop.className "value"; prop.text value ]
                Html.div [ prop.className "label"; prop.text label ]
                match subtext with
                | Some t -> Html.div [ prop.className "subtext"; prop.text t ]
                | None -> Html.none ] ] ] ]

let private kpis (s: Summary) =
    let complianceRate = s.ComplianceRateScope |> Option.defaultValue 0.0
    let complianceText =
        match s.ComplianceRateScope with
        | Some rate -> sprintf "%.1f%%\n" (rate * 100.)
        | None -> "N/A\n"
    let scopeRate = float s.DevicesInScope / float s.TotalDevices * 100.0

    Html.div [
        prop.className "kpis-section"
        prop.children [
            Html.div [
                prop.className "kpi-header"
                prop.text "Dashboard KPI" ]
            Html.div [
                prop.className "kpi-grid"
                prop.children [
                    kpiCard "📊" "Compliance" complianceText (Some $"Target: %.0f{s.Target * 100.}%")
                    kpiCard "🎯" "En Scope" (string s.DevicesInScope) (Some $"{scopeRate:.0f}% du total")
                    kpiCard "✓" "Compliant" (string s.Compliant) (Some $"{float s.Compliant / float s.DevicesInScope * 100.0:.1f}%")
                    kpiCard "⊘" "Exceptions" (string s.Excepted) (Some "Hors KPI")
                    kpiCard "⚠" "Erreurs Data" (string s.DataQualityErrors) None
                ] ] ] ]

let private filters (current: RootCause option) dispatch =
    Html.div [
        prop.className "filter-section"
        prop.children [
            Html.div [ prop.className "filter-header"; prop.text "Filtrer par cause" ]
            Html.div [
                prop.className "filter-buttons"
                prop.children [
                    Html.button [
                        prop.className (if current.IsNone then "btn-primary" else "btn-secondary")
                        prop.text "Tous"
                        prop.onClick (fun _ -> dispatch (SetFilter None)) ]
                    yield! RootCause.actionable |> List.map (fun c ->
                        Html.button [
                            prop.className (if current = Some c then "btn-primary" else "btn-secondary")
                            prop.text (RootCause.label c)
                            prop.onClick (fun _ -> dispatch (SetFilter (Some c))) ]) ] ] ] ]

let private searchBar query dispatch =
    Html.div [
        prop.className "search-section"
        prop.children [
            Html.input [
                prop.type' "text"
                prop.placeholder "Rechercher par routeur, client ou pays..."
                prop.value query
                prop.onChange (fun s -> dispatch (SetSearch s))
                prop.className "search-input" ] ] ]

let private deviceRow (device: Device) dispatch =
    Html.tr [
        prop.className "device-row"
        prop.onClick (fun _ -> dispatch (SelectDevice device.DeviceId))
        prop.children [
            Html.td [ prop.text device.RouterName ]
            Html.td [ prop.text device.Customer ]
            Html.td [ prop.text device.Country ]
            Html.td [ badge device.Cause ]
            Html.td [ Html.span [ prop.className "confidence"; prop.text device.Confidence ] ]
            Html.td [ prop.text device.Stage ]
            if device.AnomalyScore.IsSome then
                Html.td [
                    prop.className "score"
                    prop.text $"{device.AnomalyScore.Value:.3f}" ] ] ]

let private deviceTable (devices: Device list) dispatch =
    Html.div [
        prop.className "table-section"
        prop.children [
            if devices.Length > 0 then
                Html.table [
                    prop.className "device-table"
                    prop.children [
                        Html.thead [
                            Html.tr [
                                for h in [ "Routeur"; "Client"; "Pays"; "Cause"; "Confiance"; "Étage"; "Score" ] ->
                                    Html.th [ prop.text h ] ] ]
                        Html.tbody [
                            for d in devices ->
                                deviceRow d dispatch ] ] ]
            else
                Html.div [
                    prop.className "empty-state"
                    prop.text "Aucun device trouvé" ] ] ]

let private modal (diag: Diagnosis) dispatch =
    Html.div [
        prop.className "modal-overlay"
        prop.onClick (fun _ -> dispatch CloseDetail)
        prop.children [
            Html.div [
                prop.className "modal-content"
                prop.onClick (fun e -> e.stopPropagation())
                prop.children [
                    Html.div [
                        prop.className "modal-header"
                        prop.children [
                            Html.h2 [
                                prop.text $"{diag.Device.RouterName} — {RootCause.label diag.Device.Cause}" ]
                            Html.button [
                                prop.className "close-btn"
                                prop.text "✕"
                                prop.onClick (fun _ -> dispatch CloseDetail) ] ] ]
                    Html.div [
                        prop.className "modal-body"
                        prop.children [
                            Html.div [ prop.className "detail-group"; prop.children [
                                Html.label [ prop.text "Client" ]
                                Html.span [ prop.text diag.Device.Customer ] ] ]
                            Html.div [ prop.className "detail-group"; prop.children [
                                Html.label [ prop.text "Pays" ]
                                Html.span [ prop.text diag.Device.Country ] ] ]
                            Html.div [ prop.className "detail-group"; prop.children [
                                Html.label [ prop.text "Cause" ]
                                badge diag.Device.Cause ] ]
                            Html.div [ prop.className "detail-group"; prop.children [
                                Html.label [ prop.text "Confiance" ]
                                Html.span [ prop.text diag.Device.Confidence ] ] ]
                            if diag.Device.AnomalyScore.IsSome then
                                Html.div [ prop.className "detail-group"; prop.children [
                                    Html.label [ prop.text "Score Anomalie" ]
                                    Html.span [ prop.text $"{diag.Device.AnomalyScore.Value:.3f}" ] ] ]
                            Html.div [ prop.className "detail-group full"; prop.children [
                                Html.label [ prop.text "Évidences" ]
                                Html.div [
                                    prop.className "evidence-box"
                                    prop.text diag.Evidence ] ] ]
                            Html.div [ prop.className "detail-group full"; prop.children [
                                Html.label [ prop.text "Plan d'action" ]
                                Html.div [
                                    prop.className "recommendation-box"
                                    prop.text diag.Recommendation ] ] ] ] ] ] ] ]

let view model dispatch =
    Html.div [
        prop.className (if model.DarkMode then "app dark-mode" else "app")
        prop.children [
            Html.header [
                prop.className "header"
                prop.children [
                    Html.div [ prop.className "header-content"; prop.children [
                        Html.h1 [
                            prop.className "title"
                            prop.text "🎯 GINI Compliance Console" ]
                        Html.button [
                            prop.className "theme-toggle"
                            prop.text (if model.DarkMode then "☀️" else "🌙")
                            prop.onClick (fun _ -> dispatch ToggleDarkMode) ] ] ] ]
            Html.main [
                prop.className "main-content"
                prop.children [
                    match model.Error with
                    | Some e -> Html.div [
                        prop.className "error-banner"
                        prop.text $"⚠️ Erreur API: {e}" ]
                    | None -> Html.none
                    match model.Summary with
                    | Some s -> kpis s
                    | None -> Html.div [ prop.className "loading"; prop.text "⏳ Chargement…" ]
                    filters model.Filter dispatch
                    searchBar model.SearchQuery dispatch
                    let filtered =
                        model.Devices
                        |> List.filter (fun d ->
                            model.SearchQuery = "" ||
                            d.RouterName.Contains(model.SearchQuery, System.StringComparison.OrdinalIgnoreCase) ||
                            d.Customer.Contains(model.SearchQuery, System.StringComparison.OrdinalIgnoreCase) ||
                            d.Country.Contains(model.SearchQuery, System.StringComparison.OrdinalIgnoreCase))
                        |> List.skip (model.CurrentPage * model.PageSize)
                        |> List.truncate model.PageSize
                    deviceTable filtered dispatch
                    Html.div [
                        prop.className "pagination"
                        prop.children [
                            if model.CurrentPage > 0 then
                                Html.button [
                                    prop.text "◀ Précédent"
                                    prop.onClick (fun _ -> dispatch (SetPage (model.CurrentPage - 1))) ]
                            Html.span [
                                prop.className "page-info"
                                prop.text $"Page {model.CurrentPage + 1}" ]
                            if (model.CurrentPage + 1) * model.PageSize < model.Devices.Length then
                                Html.button [
                                    prop.text "Suivant ▶"
                                    prop.onClick (fun _ -> dispatch (SetPage (model.CurrentPage + 1))) ] ] ]
                ] ]
            match model.Selected with
            | Some d -> modal d dispatch
            | None -> Html.none ] ]

Program.mkProgram init update view
|> Program.withReactSynchronous "app"
|> Program.run
