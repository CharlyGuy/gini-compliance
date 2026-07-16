import { Union, Record } from "../fable_modules/fable-library-js.4.27.0/Types.js";
import { RootCauseModule_actionable, RootCauseModule_label, RootCauseModule_color, Diagnosis_$reflection, RootCause_$reflection, Device_$reflection, Summary_$reflection } from "./Domain.fs.js";
import { union_type, record_type, string_type, list_type, option_type } from "../fable_modules/fable-library-js.4.27.0/Reflection.js";
import { FSharpResult$2 } from "../fable_modules/fable-library-js.4.27.0/Result.js";
import { singleton as singleton_1, sortByDescending, truncate, map, ofArray, empty } from "../fable_modules/fable-library-js.4.27.0/List.js";
import { Cmd_none, Cmd_OfPromise_perform, Cmd_batch } from "../fable_modules/Fable.Elmish.4.4.0/cmd.fs.js";
import { fetchDiagnosis, fetchDevices, fetchSummary } from "./Api.fs.js";
import { createElement } from "react";
import { equals, comparePrimitives, int32ToString, createObj } from "../fable_modules/fable-library-js.4.27.0/Util.js";
import { reactApi } from "../fable_modules/Feliz.2.9.0/./Interop.fs.js";
import { map as map_1, singleton, append, delay, toList } from "../fable_modules/fable-library-js.4.27.0/Seq.js";
import { printf, toText } from "../fable_modules/fable-library-js.4.27.0/String.js";
import { defaultOf } from "../fable_modules/Feliz.2.9.0/../../src/../fable_modules/fable-library-js.4.27.0/Util.js";
import { ProgramModule_mkProgram, ProgramModule_run } from "../fable_modules/Fable.Elmish.4.4.0/program.fs.js";
import { Program_withReactSynchronous } from "../fable_modules/Fable.Elmish.React.4.0.0/react.fs.js";

export class Model extends Record {
    constructor(Summary, Devices, Filter, Selected, Error$) {
        super();
        this.Summary = Summary;
        this.Devices = Devices;
        this.Filter = Filter;
        this.Selected = Selected;
        this.Error = Error$;
    }
}

export function Model_$reflection() {
    return record_type("GiniFront.App.Model", [], Model, () => [["Summary", option_type(Summary_$reflection())], ["Devices", list_type(Device_$reflection())], ["Filter", option_type(RootCause_$reflection())], ["Selected", option_type(Diagnosis_$reflection())], ["Error", option_type(string_type)]]);
}

export class Msg extends Union {
    constructor(tag, fields) {
        super();
        this.tag = tag;
        this.fields = fields;
    }
    cases() {
        return ["SummaryLoaded", "DevicesLoaded", "SetFilter", "SelectDevice", "DiagnosisLoaded"];
    }
}

export function Msg_$reflection() {
    return union_type("GiniFront.App.Msg", [], Msg, () => [[["Item", union_type("Microsoft.FSharp.Core.FSharpResult`2", [Summary_$reflection(), string_type], FSharpResult$2, () => [[["ResultValue", Summary_$reflection()]], [["ErrorValue", string_type]]])]], [["Item", union_type("Microsoft.FSharp.Core.FSharpResult`2", [list_type(Device_$reflection()), string_type], FSharpResult$2, () => [[["ResultValue", list_type(Device_$reflection())]], [["ErrorValue", string_type]]])]], [["Item", option_type(RootCause_$reflection())]], [["Item", string_type]], [["Item", union_type("Microsoft.FSharp.Core.FSharpResult`2", [Diagnosis_$reflection(), string_type], FSharpResult$2, () => [[["ResultValue", Diagnosis_$reflection()]], [["ErrorValue", string_type]]])]]]);
}

export function init() {
    return [new Model(undefined, empty(), undefined, undefined, undefined), Cmd_batch(ofArray([Cmd_OfPromise_perform(fetchSummary, undefined, (Item) => (new Msg(0, [Item]))), Cmd_OfPromise_perform(fetchDevices, undefined, (Item_1) => (new Msg(1, [Item_1])))]))];
}

export function update(msg, model) {
    let matchResult, s, ds, d, e, f, name;
    switch (msg.tag) {
        case 1: {
            if (msg.fields[0].tag === 1) {
                matchResult = 3;
                e = msg.fields[0].fields[0];
            }
            else {
                matchResult = 1;
                ds = msg.fields[0].fields[0];
            }
            break;
        }
        case 4: {
            if (msg.fields[0].tag === 1) {
                matchResult = 3;
                e = msg.fields[0].fields[0];
            }
            else {
                matchResult = 2;
                d = msg.fields[0].fields[0];
            }
            break;
        }
        case 2: {
            matchResult = 4;
            f = msg.fields[0];
            break;
        }
        case 3: {
            matchResult = 5;
            name = msg.fields[0];
            break;
        }
        default:
            if (msg.fields[0].tag === 1) {
                matchResult = 3;
                e = msg.fields[0].fields[0];
            }
            else {
                matchResult = 0;
                s = msg.fields[0].fields[0];
            }
    }
    switch (matchResult) {
        case 0:
            return [new Model(s, model.Devices, model.Filter, model.Selected, model.Error), Cmd_none()];
        case 1:
            return [new Model(model.Summary, ds, model.Filter, model.Selected, model.Error), Cmd_none()];
        case 2:
            return [new Model(model.Summary, model.Devices, model.Filter, d, model.Error), Cmd_none()];
        case 3:
            return [new Model(model.Summary, model.Devices, model.Filter, model.Selected, e), Cmd_none()];
        case 4:
            return [new Model(model.Summary, model.Devices, f, undefined, model.Error), Cmd_OfPromise_perform(fetchDevices, f, (Item) => (new Msg(1, [Item])))];
        default:
            return [model, Cmd_OfPromise_perform(fetchDiagnosis, name, (Item_1) => (new Msg(4, [Item_1])))];
    }
}

function badge(cause) {
    return createElement("span", {
        className: "badge",
        style: {
            backgroundColor: RootCauseModule_color(cause) + "22",
            color: RootCauseModule_color(cause),
        },
        children: RootCauseModule_label(cause),
    });
}

function kpiCard(label, value) {
    let elems;
    return createElement("div", createObj(ofArray([["className", "card"], (elems = [createElement("div", {
        className: "v",
        children: value,
    }), createElement("div", {
        className: "l",
        children: label,
    })], ["children", reactApi.Children.toArray(Array.from(elems))])])));
}

function kpis(s) {
    let elems;
    return createElement("div", createObj(ofArray([["className", "kpis"], (elems = toList(delay(() => append(singleton(kpiCard("Devices en scope", int32ToString(s.TotalDevices - s.Excepted))), delay(() => {
        let arg, arg_1;
        return append(singleton(kpiCard("Compliance (scope)", (arg = (s.ComplianceRateScope * 100), (arg_1 = (s.Target * 100), toText(printf("%.1f%% / %.0f%%"))(arg)(arg_1))))), delay(() => append(singleton(kpiCard("Exceptions (hors KPI)", int32ToString(s.Excepted))), delay(() => map((tupledArg) => {
            const c = tupledArg[0];
            const n = tupledArg[1] | 0;
            return kpiCard(RootCauseModule_label(c), int32ToString(n));
        }, truncate(3, sortByDescending((tuple) => tuple[1], s.Breakdown, {
            Compare: comparePrimitives,
        })))))));
    })))), ["children", reactApi.Children.toArray(Array.from(elems))])])));
}

function filters(current, dispatch) {
    let elems;
    return createElement("div", createObj(ofArray([["className", "filters"], (elems = toList(delay(() => append(singleton(createElement("button", {
        className: (current == null) ? "active" : "",
        children: "Tous",
        onClick: (_arg) => {
            dispatch(new Msg(2, [undefined]));
        },
    })), delay(() => map((c) => createElement("button", {
        className: equals(current, c) ? "active" : "",
        children: RootCauseModule_label(c),
        onClick: (_arg_1) => {
            dispatch(new Msg(2, [c]));
        },
    }), RootCauseModule_actionable))))), ["children", reactApi.Children.toArray(Array.from(elems))])])));
}

function deviceTable(devices, dispatch) {
    let elems_1, children_2, children, children_6;
    return createElement("table", createObj(singleton_1((elems_1 = [(children_2 = singleton_1((children = toList(delay(() => map_1((h) => createElement("th", {
        children: h,
    }), ["Routeur", "Client", "Pays", "Cause", "Confiance", "Étage"]))), createElement("tr", {
        children: reactApi.Children.toArray(Array.from(children)),
    }))), createElement("thead", {
        children: reactApi.Children.toArray(Array.from(children_2)),
    })), (children_6 = toList(delay(() => map_1((d) => {
        let elems, children_4;
        return createElement("tr", createObj(ofArray([["onClick", (_arg) => {
            dispatch(new Msg(3, [d.RouterName]));
        }], (elems = [createElement("td", {
            children: d.RouterName,
        }), createElement("td", {
            children: d.Customer,
        }), createElement("td", {
            children: d.Country,
        }), (children_4 = singleton_1(badge(d.Cause)), createElement("td", {
            children: reactApi.Children.toArray(Array.from(children_4)),
        })), createElement("td", {
            children: d.Confidence,
        }), createElement("td", {
            children: d.Stage,
        })], ["children", reactApi.Children.toArray(Array.from(elems))])])));
    }, devices))), createElement("tbody", {
        children: reactApi.Children.toArray(Array.from(children_6)),
    }))], ["children", reactApi.Children.toArray(Array.from(elems_1))]))));
}

function detail(diag) {
    let elems_1, elems;
    return createElement("div", createObj(ofArray([["className", "detail card"], (elems_1 = [createElement("h3", {
        children: (diag.Device.RouterName + " — ") + RootCauseModule_label(diag.Device.Cause),
    }), createElement("pre", {
        children: "Evidence : " + diag.Evidence,
    }), createElement("div", createObj(ofArray([["className", "reco"], (elems = [createElement("strong", {
        children: "Plan d\'action : ",
    }), createElement("span", {
        children: diag.Recommendation,
    })], ["children", reactApi.Children.toArray(Array.from(elems))])])))], ["children", reactApi.Children.toArray(Array.from(elems_1))])])));
}

export function view(model, dispatch) {
    let elems_1;
    return createElement("div", createObj(singleton_1((elems_1 = toList(delay(() => {
        let elems;
        return append(singleton(createElement("h1", createObj(singleton_1((elems = [createElement("span", {
            children: "GINI ",
        }), "Compliance — Console CSM"], ["children", reactApi.Children.toArray(Array.from(elems))]))))), delay(() => {
            let matchValue, e;
            return append((matchValue = model.Error, (matchValue == null) ? singleton(defaultOf()) : ((e = matchValue, singleton(createElement("div", {
                className: "card",
                style: {
                    color: "#e05d5d",
                },
                children: "Erreur API : " + e,
            }))))), delay(() => {
                let matchValue_1, s;
                return append((matchValue_1 = model.Summary, (matchValue_1 == null) ? singleton(createElement("p", {
                    children: "Chargement des KPIs…",
                })) : ((s = matchValue_1, singleton(kpis(s))))), delay(() => append(singleton(filters(model.Filter, dispatch)), delay(() => append(singleton(deviceTable(model.Devices, dispatch)), delay(() => {
                    const matchValue_2 = model.Selected;
                    if (matchValue_2 == null) {
                        return singleton(defaultOf());
                    }
                    else {
                        const d = matchValue_2;
                        return singleton(detail(d));
                    }
                }))))));
            }));
        }));
    })), ["children", reactApi.Children.toArray(Array.from(elems_1))]))));
}

ProgramModule_run(Program_withReactSynchronous("app", ProgramModule_mkProgram(init, update, view)));

