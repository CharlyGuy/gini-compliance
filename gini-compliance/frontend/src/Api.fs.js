import { list as list_1, fromString, value as value_15, fromValue, keyValuePairs, int, float, map, oneOf, string, object } from "../fable_modules/Thoth.Json.10.5.1/Decode.fs.js";
import { flatten, defaultArg } from "../fable_modules/fable-library-js.4.27.0/Option.js";
import { RootCauseModule_apiValue, Diagnosis, Summary, Device, RootCauseModule_parse } from "./Domain.fs.js";
import { empty, map as map_1, ofArray } from "../fable_modules/fable-library-js.4.27.0/List.js";
import { uncurry2 } from "../fable_modules/fable-library-js.4.27.0/Util.js";
import { PromiseBuilder__Delay_62FBFDE1, PromiseBuilder__Run_212F1D4B } from "../fable_modules/Fable.Promise.2.2.2/Promise.fs.js";
import { promise } from "../fable_modules/Fable.Promise.2.2.2/PromiseImpl.fs.js";
import { fetch$ } from "../fable_modules/Fable.Fetch.2.7.0/Fetch.fs.js";

const deviceDecoder = (path_11) => ((v) => object((get$) => {
    let objectArg, objectArg_1, objectArg_2, objectArg_3, objectArg_4, objectArg_5, objectArg_6;
    return new Device((objectArg = get$.Required, objectArg.Field("router_name", string)), defaultArg((objectArg_1 = get$.Optional, objectArg_1.Field("customer", string)), ""), defaultArg((objectArg_2 = get$.Optional, objectArg_2.Field("country", string)), ""), RootCauseModule_parse((objectArg_3 = get$.Required, objectArg_3.Field("cause", string))), defaultArg((objectArg_4 = get$.Optional, objectArg_4.Field("confidence", string)), ""), defaultArg((objectArg_5 = get$.Optional, objectArg_5.Field("stage", string)), ""), flatten((objectArg_6 = get$.Optional, objectArg_6.Field("anomaly_score", (path_10, value_14) => oneOf(ofArray([(path_7) => ((value_11) => map((Value) => Value, float, path_7, value_11)), (path_9) => ((value_13) => map((_arg) => undefined, string, path_9, value_13))]), path_10, value_14)))));
}, path_11, v));

const summaryDecoder = (path_3) => ((v_1) => object((get$) => {
    let objectArg, objectArg_1, objectArg_2, objectArg_3, objectArg_4, objectArg_5;
    return new Summary((objectArg = get$.Required, objectArg.Field("total_devices", uncurry2(int))), (objectArg_1 = get$.Required, objectArg_1.Field("compliant", uncurry2(int))), (objectArg_2 = get$.Required, objectArg_2.Field("excepted", uncurry2(int))), (objectArg_3 = get$.Required, objectArg_3.Field("compliance_rate_scope", float)), (objectArg_4 = get$.Required, objectArg_4.Field("target", float)), map_1((tupledArg) => {
        const k = tupledArg[0];
        const v = tupledArg[1] | 0;
        return [RootCauseModule_parse(k), v];
    }, (objectArg_5 = get$.Required, objectArg_5.Field("non_compliance_breakdown", (path_2, value_2) => keyValuePairs(uncurry2(int), path_2, value_2)))));
}, path_3, v_1));

const diagnosisDecoder = (path_2) => ((v_1) => object((get$) => {
    let matchValue, e, d, objectArg, objectArg_1;
    return new Diagnosis((matchValue = fromValue("", uncurry2(deviceDecoder), get$.Required.Raw(value_15)), (matchValue.tag === 1) ? ((e = matchValue.fields[0], (() => {
        throw new Error(e);
    })())) : ((d = matchValue.fields[0], d))), defaultArg((objectArg = get$.Optional, objectArg.Field("evidence", string)), ""), defaultArg((objectArg_1 = get$.Optional, objectArg_1.Field("recommendation", string)), ""));
}, path_2, v_1));

function getJson(url, decoder) {
    return PromiseBuilder__Run_212F1D4B(promise, PromiseBuilder__Delay_62FBFDE1(promise, () => (fetch$(url, empty()).then((_arg) => {
        const resp = _arg;
        return resp.text().then((_arg_1) => {
            const text = _arg_1;
            return Promise.resolve(fromString(decoder, text));
        });
    }))));
}

export function fetchSummary() {
    return getJson("/api/summary", uncurry2(summaryDecoder));
}

export function fetchDevices(cause) {
    let url;
    if (cause == null) {
        url = "/api/devices";
    }
    else {
        const c = cause;
        url = ("/api/devices?cause=" + RootCauseModule_apiValue(c));
    }
    return getJson(url, (path, value) => list_1(uncurry2(deviceDecoder), path, value));
}

export function fetchDiagnosis(router) {
    return getJson("/api/devices/" + router, uncurry2(diagnosisDecoder));
}

