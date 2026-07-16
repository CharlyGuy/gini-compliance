import { Record, Union } from "../fable_modules/fable-library-js.4.27.0/Types.js";
import { list_type, tuple_type, int32_type, record_type, option_type, float64_type, string_type, union_type } from "../fable_modules/fable-library-js.4.27.0/Reflection.js";
import { ofArray } from "../fable_modules/fable-library-js.4.27.0/List.js";

export class RootCause extends Union {
    constructor(tag, fields) {
        super();
        this.tag = tag;
        this.fields = fields;
    }
    cases() {
        return ["Excepted", "NotMonitored", "WrongIp", "StatusDesync", "SnmpMisconfig", "MultiDesalign", "Unknown", "Compliant"];
    }
}

export function RootCause_$reflection() {
    return union_type("GiniFront.Domain.RootCause", [], RootCause, () => [[], [], [], [], [], [], [], []]);
}

export function RootCauseModule_parse(s) {
    const matchValue = s.trim().toUpperCase();
    switch (matchValue) {
        case "EXCEPTED":
            return new RootCause(0, []);
        case "NOT_MONITORED":
            return new RootCause(1, []);
        case "WRONG_IP":
            return new RootCause(2, []);
        case "STATUS_DESYNC":
            return new RootCause(3, []);
        case "SNMP_MISCONFIG":
            return new RootCause(4, []);
        case "MULTI_DESALIGN":
            return new RootCause(5, []);
        case "COMPLIANT":
            return new RootCause(7, []);
        default:
            return new RootCause(6, []);
    }
}

/**
 * Matching EXHAUSTIF : le compilateur refuse un cas manquant.
 */
export function RootCauseModule_label(_arg) {
    switch (_arg.tag) {
        case 1:
            return "Non monitoré";
        case 2:
            return "IP erronée";
        case 3:
            return "Statut désynchronisé";
        case 4:
            return "SNMP mal configuré";
        case 5:
            return "Désalignement multi-SI";
        case 6:
            return "À investiguer";
        case 7:
            return "Compliant";
        default:
            return "Exception";
    }
}

export function RootCauseModule_color(_arg) {
    switch (_arg.tag) {
        case 0:
            return "#8b95a1";
        case 1:
        case 2:
            return "#e05d5d";
        case 3:
        case 5:
            return "#e8b23e";
        case 4:
            return "#d98cff";
        case 6:
            return "#ff7900";
        default:
            return "#4caf7d";
    }
}

export function RootCauseModule_apiValue(_arg) {
    switch (_arg.tag) {
        case 1:
            return "NOT_MONITORED";
        case 2:
            return "WRONG_IP";
        case 3:
            return "STATUS_DESYNC";
        case 4:
            return "SNMP_MISCONFIG";
        case 5:
            return "MULTI_DESALIGN";
        case 6:
            return "UNKNOWN";
        case 7:
            return "COMPLIANT";
        default:
            return "EXCEPTED";
    }
}

export const RootCauseModule_actionable = ofArray([new RootCause(2, []), new RootCause(4, []), new RootCause(1, []), new RootCause(3, []), new RootCause(5, []), new RootCause(6, []), new RootCause(0, [])]);

export class Device extends Record {
    constructor(RouterName, Customer, Country, Cause, Confidence, Stage, AnomalyScore) {
        super();
        this.RouterName = RouterName;
        this.Customer = Customer;
        this.Country = Country;
        this.Cause = Cause;
        this.Confidence = Confidence;
        this.Stage = Stage;
        this.AnomalyScore = AnomalyScore;
    }
}

export function Device_$reflection() {
    return record_type("GiniFront.Domain.Device", [], Device, () => [["RouterName", string_type], ["Customer", string_type], ["Country", string_type], ["Cause", RootCause_$reflection()], ["Confidence", string_type], ["Stage", string_type], ["AnomalyScore", option_type(float64_type)]]);
}

export class Diagnosis extends Record {
    constructor(Device, Evidence, Recommendation) {
        super();
        this.Device = Device;
        this.Evidence = Evidence;
        this.Recommendation = Recommendation;
    }
}

export function Diagnosis_$reflection() {
    return record_type("GiniFront.Domain.Diagnosis", [], Diagnosis, () => [["Device", Device_$reflection()], ["Evidence", string_type], ["Recommendation", string_type]]);
}

export class Summary extends Record {
    constructor(TotalDevices, Compliant, Excepted, ComplianceRateScope, Target, Breakdown) {
        super();
        this.TotalDevices = (TotalDevices | 0);
        this.Compliant = (Compliant | 0);
        this.Excepted = (Excepted | 0);
        this.ComplianceRateScope = ComplianceRateScope;
        this.Target = Target;
        this.Breakdown = Breakdown;
    }
}

export function Summary_$reflection() {
    return record_type("GiniFront.Domain.Summary", [], Summary, () => [["TotalDevices", int32_type], ["Compliant", int32_type], ["Excepted", int32_type], ["ComplianceRateScope", float64_type], ["Target", float64_type], ["Breakdown", list_type(tuple_type(RootCause_$reflection(), int32_type))]]);
}

