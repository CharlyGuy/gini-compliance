module GiniFront.App

open Elmish
open Elmish.React
open Feliz
open GiniFront.Domain
open GiniFront.Api

type Model = {
    Summary: Summary option
    Devices: Device list
    Filter: RootCause option
    Selected: Diagnosis option
    Error: string option
}

type Msg =
    | SummaryLoaded of Result<Summary, string>
    | DevicesLoaded of Result<Device list, string>
    | SetFilter of RootCause option
    | SelectDevice of string
    | DiagnosisLoaded of Result<Diagnosis, string>
    | CloseDetail

let init () =
    { Summary = None; Devices = []; Filter = None; Selected = None; Error = None },
    Cmd.batch [
        Cmd.OfPromise.perform fetchSummary () SummaryLoaded
        Cmd.OfPromise.perform fetchDevices None DevicesLoaded ]

let update msg model =
    match msg with
    | SummaryLoaded (Ok s) -> { model with Summary = Some s }, Cmd.none
    | DevicesLoaded (Ok ds) -> { model with Devices = ds }, Cmd.none
    | DiagnosisLoaded (Ok d) -> { model with Selected = Some d }, Cmd.none
    | SummaryLoaded (Error e) | DevicesLoaded (Error e) | DiagnosisLoaded (Error e) ->
        { model with Error = Some e }, Cmd.none
    | SetFilter f ->
        { model with Filter = f; Selected = None },
        Cmd.OfPromise.perform fetchDevices f DevicesLoaded
    | SelectDevice id ->
        model, Cmd.OfPromise.perform fetchDiagnosis id DiagnosisLoaded
    | CloseDetail -> { model with Selected = None }, Cmd.none

let private badge (cause: RootCause) =
    Html.span [
        prop.className "badge"
        prop.style [ style.backgroundColor (RootCause.color cause + "33")
                     style.color (RootCause.color cause) ]
        prop.text (RootCause.label cause) ]

let private kpiCard (label: string) (value: string) =
    Html.div [ prop.className "card"; prop.children [
        Html.div [ prop.className "v"; prop.text value ]
        Html.div [ prop.className "l"; prop.text label ] ] ]

let private kpis (s: Summary) =
    let compliance =
        match s.ComplianceRateScope with
        | Some rate -> sprintf "%.1f%% / %.0f%%" (rate * 100.) (s.Target * 100.)
        | None -> "N/A (scope vide)"
    Html.div [ prop.className "kpis"; prop.children [
        kpiCard "Devices en scope" (string s.DevicesInScope)
        kpiCard "Compliance (scope)" compliance
        kpiCard "Exceptions (hors KPI)" (string s.Excepted)
        if s.DataQualityErrors > 0 then
            kpiCard "Erreurs de données" (string s.DataQualityErrors)
        yield! s.Breakdown
               |> List.sortByDescending snd
               |> List.truncate 3
               |> List.map (fun (c, n) -> kpiCard (RootCause.label c) (string n)) ] ]

let private filters (current: RootCause option) dispatch =
    Html.div [ prop.className "filters"; prop.children [
        Html.button [
            prop.className (if current.IsNone then "active" else "")
            prop.text "Tous"
            prop.onClick (fun _ -> dispatch (SetFilter None)) ]
        yield! RootCause.actionable |> List.map (fun c ->
            Html.button [
                prop.className (if current = Some c then "active" else "")
                prop.text (RootCause.label c)
                prop.onClick (fun _ -> dispatch (SetFilter (Some c))) ]) ] ]

let private deviceTable (devices: Device list) dispatch =
    Html.table [ prop.children [
        Html.thead [ Html.tr [
            for h in [ "Routeur"; "Client"; "Pays"; "Cause"; "Confiance"; "Étage" ] ->
                Html.th [ prop.text h ] ] ]
        Html.tbody [
            for d in devices ->
                Html.tr [
                    prop.onClick (fun _ -> dispatch (SelectDevice d.DeviceId))
                    prop.children [
                        Html.td [ prop.text d.RouterName ]
                        Html.td [ prop.text d.Customer ]
                        Html.td [ prop.text d.Country ]
                        Html.td [ badge d.Cause ]
                        Html.td [ prop.text d.Confidence ]
                        Html.td [ prop.text d.Stage ] ] ] ] ] ]

let private detail (diag: Diagnosis) dispatch =
    Html.div [ prop.className "detail card"; prop.children [
        Html.h3 [ prop.text (diag.Device.RouterName + " — " + RootCause.label diag.Device.Cause) ]
        Html.pre [ prop.text ("Evidence : " + diag.Evidence) ]
        Html.div [ prop.className "reco"; prop.children [
            Html.strong [ prop.text "Plan d'action : " ]
            Html.span [ prop.text diag.Recommendation ] ] ]
        Html.button [
            prop.className "close-btn"
            prop.text "Fermer"
            prop.onClick (fun _ -> dispatch CloseDetail) ] ] ]

let view model dispatch =
    Html.div [ prop.children [
        Html.h1 [ prop.children [
            Html.span [ prop.text "GINI " ]
            Html.text "Compliance — Console CSM" ] ]
        match model.Error with
        | Some e -> Html.div [ prop.className "card"
                               prop.style [ style.color "#e05d5d" ]
                               prop.text ("Erreur API : " + e) ]
        | None -> Html.none
        match model.Summary with
        | Some s -> kpis s
        | None -> Html.p [ prop.text "Chargement des KPIs…" ]
        filters model.Filter dispatch
        deviceTable model.Devices dispatch
        match model.Selected with
        | Some d -> detail d dispatch
        | None -> Html.none ] ]

Program.mkProgram init update view
|> Program.withReactSynchronous "app"
|> Program.run
