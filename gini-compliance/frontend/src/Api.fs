module GiniFront.Api

open Fable.Core
open Fetch
open Thoth.Json
open GiniFront.Domain

/// Décodage VALIDANT : un payload structurellement invalide est rejeté
/// au décodage (Result.Error), jamais affiché silencieusement faux.

let private deviceDecoder : Decoder<Device> =
    Decode.object (fun get ->
        { DeviceId = get.Required.Field "device_id" Decode.string
          RouterName = get.Required.Field "router_name" Decode.string
          Customer = get.Optional.Field "customer" Decode.string |> Option.defaultValue ""
          Country = get.Optional.Field "country" Decode.string |> Option.defaultValue ""
          Cause = get.Required.Field "cause" Decode.string |> RootCause.parse
          Confidence = get.Optional.Field "confidence" Decode.string |> Option.defaultValue ""
          Stage = get.Optional.Field "stage" Decode.string |> Option.defaultValue ""
          AnomalyScore =
            get.Optional.Field "anomaly_score" (Decode.oneOf [
                Decode.float |> Decode.map Some
                Decode.string |> Decode.map (fun _ -> None) ])
            |> Option.flatten })

let private summaryDecoder : Decoder<Summary> =
    Decode.object (fun get ->
        { TotalDevices = get.Required.Field "total_devices" Decode.int
          Compliant = get.Required.Field "compliant" Decode.int
          Excepted = get.Required.Field "excepted" Decode.int
          DevicesInScope = get.Required.Field "devices_in_scope" Decode.int
          ComplianceRateScope = get.Optional.Field "compliance_rate_scope" Decode.float
          DataQualityErrors = get.Optional.Field "data_quality_errors" Decode.int |> Option.defaultValue 0
          Target = get.Required.Field "target" Decode.float
          Breakdown =
            get.Required.Field "non_compliance_breakdown"
                (Decode.keyValuePairs Decode.int)
            |> List.map (fun (k, v) -> RootCause.parse k, v) })

let private diagnosisDecoder : Decoder<Diagnosis> =
    Decode.object (fun get ->
        { Device =
            match Decode.fromValue "" deviceDecoder (get.Required.Raw Decode.value) with
            | Ok d -> d
            | Error e -> failwith e
          Evidence = get.Optional.Field "evidence" Decode.string |> Option.defaultValue ""
          Recommendation =
            get.Optional.Field "recommendation" Decode.string |> Option.defaultValue "" })

let private getJson (url: string) (decoder: Decoder<'T>) : JS.Promise<Result<'T, string>> =
    promise {
        let! resp = fetch url []
        let! text = resp.text ()
        if not resp.Ok then
            return Error (sprintf "HTTP %i: %s" resp.Status text)
        else
            return Decode.fromString decoder text
    }

let fetchSummary () = getJson "/api/summary" summaryDecoder

let fetchDevices (cause: RootCause option) =
    let url =
        match cause with
        | Some c -> "/api/devices?cause=" + RootCause.apiValue c
        | None -> "/api/devices"
    getJson url (Decode.list deviceDecoder)

let fetchDiagnosis (deviceId: string) =
    getJson ("/api/devices/" + JS.encodeURIComponent deviceId) diagnosisDecoder
