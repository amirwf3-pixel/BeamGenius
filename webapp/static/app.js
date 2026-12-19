(() => {
  "use strict";

  const MISSING = "در دسترس نیست";

  const $ = (id) => document.getElementById(id);

  const form = $("design-form");
  const submitBtn = $("submit-btn");
  const submitSpinner = $("submit-spinner");
  const formError = $("form-error");
  const serviceStatus = $("service-status");
  const resultsPanel = $("results-panel");
  const resultsEmpty = $("results-empty");
  const resultsLoading = $("results-loading");
  const resultsError = $("results-error");
  const resultsErrorTitle = $("results-error-title");
  const resultsErrorMessage = $("results-error-message");
  const resultsContent = $("results-content");
  const resultBody = $("result-body");
  const reportMetaText = $("report-meta-text");
  const resultAnnouncer = $("result-announcer");
  const errorBackBtn = $("error-back-btn");
  const editInputsBtn = $("edit-inputs-btn");
  const downloadJsonBtn = $("download-json-btn");
  const downloadTextBtn = $("download-text-btn");
  const printBtn = $("print-btn");
  const loadSampleBtn = $("load-sample-btn");

  const state = {
    isLoading: false,
    result: null,
    request: null,
  };

  const FIELD_LABELS = {
    bw_mm: "عرض مقطع",
    h_mm: "ارتفاع کل مقطع",
    d_effective_mm: "عمق مؤثر",
    clear_cover_mm: "پوشش بتن",
    stirrup_diameter_mm: "قطر خاموت",
    is_bundled: "دسته‌ای بودن میلگردهای طولی",
    fc_prime_mpa: "مقاومت مشخصه فشاری بتن",
    concrete_weight_class: "رده وزن بتن",
    fy_mpa: "تنش تسلیم فولاد طولی",
    fyt_mpa: "تنش تسلیم فولاد عرضی",
    steel_grade: "گرید فولاد",
    coating_class: "پوشش میلگرد",
    mu_nmm: "گشتاور خمشی طراحی",
    vu_n: "نیروی برشی طراحی",
    nu_n: "نیروی محوری طراحی",
    aggregate_size_mm: "بزرگ‌ترین اندازه سنگدانه",
    exposure: "شرایط محیطی پوشش",
    member_class: "رده عضو سازه‌ای",
    reinforcement_type: "نوع میلگرد برای قاعده پوشش",
    support_type: "نوع تکیه‌گاه",
    anchorage_length_mm: "طول دسترس مهار در تکیه‌گاه",
    anchorage_confined: "مهار انتهای میلگرد در تکیه‌گاه",
    top_bar_placement: "قرارگیری میلگرد کششی در لایه بالایی",
    stirrup_legs: "تعداد ساق خاموت",
    stirrup_spacing_mm: "فاصله طولی خاموت‌ها",
    tie_diameter_mm: "قطر خاموت عرضی تأمین‌شده",
    tie_clear_spacing_mm: "فاصله آزاد خاموت‌های عرضی",
    tie_spacing_mm: "فاصله مرکز‌به‌مرکز خاموت‌های عرضی",
    longitudinal_yield_strength_mpa: "تنش تسلیم صریح فولاد طولی برای قوانین خاموت",
  };

  const KEY_LABELS = {
    ...FIELD_LABELS,
    schema_version: "نسخه طرح‌واره",
    report_kind: "نوع گزارش",
    mode: "حالت",
    inputs: "ورودی‌های گزارش",
    overall_status: "وضعیت کلی",
    is_finalizable: "قابل نهایی‌سازی",
    anchorage_verified: "تأیید مهار",
    check_verdict: "حکم کنترل",
    check_verdict_reason: "دلیل حکم کنترل",
    as_design: "مساحت آرماتور لازم (طراحی)",
    candidates: "کاندیدها",
    compliant_candidate_count: "تعداد کاندیدهای منطبق",
    recommended_candidate: "کاندید پیشنهادی",
    recommendation_status: "وضعیت پیشنهاد",
    selection_rationale: "مبنای انتخاب",
    finalization: "نهایی‌سازی",
    anchorage_evidence: "شواهد مهار",
    per_candidate_checks: "کنترل‌های هر کاندید",
    checks_summary: "خلاصه کنترل‌ها",
    shear: "طراحی برشی",
    development_length_steps: "گام‌های طول توسعه",
    flexural_extension: "امتداد خمشی",
    diagnostics: "تشخیص‌ها",
    limitations: "محدودیت‌ها",
    warnings: "هشدارها",
    geometry: "هندسه",
    concrete: "بتن",
    rebar: "فولاد میلگرد",
    design_actions: "بارهای طراحی",
    catalog_constraints: "محدودیت‌های کاتالوگ",
    detailing: "پوشش و جزئیات",
    anchorage: "مهار",
    governance: "حکمرانی",
    origins: "منشأ ورودی‌ها",
    value: "مقدار",
    unit: "واحد",
    status: "وضعیت",
    is_provisional: "موقت است",
    finalization_scope: "دامنه نهایی‌سازی",
    construction_readiness: "آمادگی ساخت",
    status_meaning: "معنای وضعیت",
    unresolved_checks: "کنترل‌های حل‌نشده",
    run_unresolved_checks_by_scope: "کنترل‌های حل‌نشده بر حسب دامنه",
    enumeration_blocker_count: "تعداد مسدودکننده‌های شمارش",
    enumeration_blockers: "مسدودکننده‌های شمارش",
    reason: "دلیل",
    note: "یادداشت",
    scope_note: "یادداشت دامنه",
    blocker_count: "تعداد مسدودکننده‌ها",
    blockers: "مسدودکننده‌ها",
    kind: "نوع",
    scope: "دامنه",
    label: "برچسب",
    count: "تعداد",
    rule_id: "شناسه قاعده",
    label_meaning: "معنای برچسب",
    groups: "گروه‌های میلگرد",
    total_bar_count: "تعداد کل میلگردها",
    total_area: "مساحت کل",
    target_area: "مساحت هدف",
    excess_area: "مساحت مازاد",
    constructability_verified: "تأیید ساخت‌پذیری",
    bar_diameter_mm: "قطر میلگرد",
    bar_count: "تعداد میلگرد",
    layer_index: "شماره لایه",
    centroid_from_tension_face_mm: "فاصله مرکز تا سطح کششی",
    total_area_mm2: "مساحت کل گروه",
    items: "موارد",
    index: "شماره",
    candidate_label: "برچسب کاندید",
    candidate: "کاندید",
    is_compliant: "منطبق است",
    block_reason: "دلیل مسدودسازی",
    eligible_for_recommendation: "واجد شرایط پیشنهاد",
    recommendation_ineligibility_reason: "دلیل عدم واجد شرایط بودن برای پیشنهاد",
    checks: "کنترل‌ها",
    name: "نام",
    step: "گام",
    evaluation_outcome: "نتیجه ارزیابی",
    verification_status: "وضعیت تأیید",
    source_document: "سند مبنا",
    clause_or_equation: "بند یا رابطه",
    pdf_page: "صفحه PDF",
    printed_page: "صفحه چاپی",
    symbolic_formula: "فرمول نمادین",
    final_result: "نتیجه نهایی",
    normalized_inputs: "ورودی‌های نرمال‌شده",
    intermediate_values: "مقادیر میانی",
    message: "پیام",
    PASS: "قبول",
    FAIL: "رد",
    NOT_EVALUATED: "ارزیابی‌نشده",
    UNVERIFIED_RULE_BLOCKED: "مسدود به‌دلیل قاعده تأییدنشده",
    is_shear_design_requested: "طراحی برشی درخواست شده است",
    shear_compliant: "منطبق با برش",
    shear_compliant_status: "وضعیت انطباق برشی",
    required_av_over_s: "Av/s لازم",
    minimum_av_over_s: "حداقل Av/s",
    s_max: "حداکثر فاصله مجاز خاموت",
    provided_stirrups: "خاموت‌های تأمین‌شده",
    effective_provided_tie_diameter_mm: "قطر مؤثر خاموت تأمین‌شده",
    effective_provided_spacing_s_mm: "فاصله مؤثر خاموت تأمین‌شده",
    stirrup_selection: "انتخاب خاموت",
    steps: "گام‌ها",
    domain: "دامنه",
    is_blocked: "مسدود است",
    blocked_case_count: "تعداد موارد مسدود",
    cases: "موارد",
    mostofinejad_evidence: "شواهد Mostofinejad",
    run_outcome: "نتیجه اجرا",
    is_requested: "درخواست شده است",
    policy_id: "شناسه سیاست",
    objective: "هدف",
    selected_label: "برچسب انتخاب‌شده",
    selected_total_area: "مساحت کل انتخاب‌شده",
    selected_excess_area: "مساحت مازاد انتخاب‌شده",
    selected_bar_count: "تعداد میلگرد انتخاب‌شده",
    runner_up_label: "برچسب گزینه دوم",
    runner_up_excess_area: "مساحت مازاد گزینه دوم",
    selection_margin: "حاشیه انتخاب",
    decided_by_tie_break: "با شکست تساوی تعیین شده",
    selected_effective_depth: "عمق مؤثر انتخاب‌شده",
    selected_capacity: "ظرفیت انتخاب‌شده",
    selected_capacity_margin: "حاشیه ظرفیت انتخاب‌شده",
    runner_up_capacity: "ظرفیت گزینه دوم",
    runner_up_capacity_margin: "حاشیه ظرفیت گزینه دوم",
    capacity_margin_given_up: "حاشیه ظرفیت واگذارشده",
    policy_first_choice_label: "انتخاب اول سیاست",
    withheld_candidate_count: "تعداد کاندیدهای نگه‌داشته‌شده",
    withheld_candidate_labels: "برچسب کاندیدهای نگه‌داشته‌شده",
    search_bounds: "مرزهای جست‌وجو",
    bounds_sensitivity: "حساسیت مرزها",
    min_bars: "حداقل تعداد میلگرد",
    max_bars: "حداکثر تعداد میلگرد",
    max_excess_ratio: "حداکثر نسبت مازاد",
    allow_mixed_two_sizes: "اجازه ترکیب دو قطر",
    hidden_lower_excess_count: "تعداد موارد مازاد کمتر پنهان",
    hidden_lowest_area: "کمترین مساحت پنهان",
    hidden_examples: "نمونه‌های پنهان",
    probe_max_bars: "حداکثر میلگرد کاوش",
    selected_is_uniform_diameter: "قطر انتخاب‌شده یکنواخت است",
    severity: "شدت",
    code: "کد",
    category: "دسته",
    title: "عنوان",
    description: "توضیح",
    details: "جزئیات",
    data: "داده",
    context: "زمینه",
    source: "منبع",
    unit_code: "کد واحد",
  };

  const STATUS_META = {
    PASS: { fa: "قبول", tone: "pass" },
    FAIL: { fa: "رد", tone: "fail" },
    FAILURE: { fa: "شکست", tone: "fail" },
    NOT_FINALIZABLE: { fa: "غیرقابل نهایی‌سازی", tone: "fail" },
    UNVERIFIED_RULE_BLOCKED: { fa: "مسدود به‌دلیل قاعده تأییدنشده", tone: "warn" },
    PROVISIONAL: { fa: "پیشنهاد موقت", tone: "warn" },
    WARNING: { fa: "هشدار", tone: "warn" },
    BLOCKED: { fa: "مسدود", tone: "warn" },
    NOT_ESTABLISHED: { fa: "احرازنشده", tone: "warn" },
    FINAL: { fa: "نهایی‌شده (قاعده نرم‌افزاری)", tone: "pass" },
    NONE: { fa: "بدون پیشنهاد", tone: "neutral" },
    COMPUTED: { fa: "محاسبه‌شده", tone: "neutral" },
    NOT_EVALUATED: { fa: "ارزیابی‌نشده", tone: "muted" },
    NOT_REQUESTED: { fa: "درخواست‌نشده", tone: "muted" },
    REQUIRED: { fa: "الزامی", tone: "neutral" },
    SUPPLIED: { fa: "تأمین‌شده توسط کاربر", tone: "pass" },
    DEFAULT: { fa: "پیش‌فرض", tone: "neutral" },
    ABSENT: { fa: "واردنشده", tone: "muted" },
    ERROR: { fa: "خطا", tone: "fail" },
    INFO: { fa: "اطلاعات", tone: "neutral" },
  };

  const OVERALL_DESCRIPTIONS = {
    PASS:
      "همه کنترل‌های لازم اجراشده در این اجرا قبول شده‌اند. این وضعیت نتیجه گزارش مهندسی قواعد نرم‌افزاری است و به‌تنهایی به‌معنای آماده‌به‌ساخت بودن یا مجوز ساخت نیست.",
    FAIL:
      "حداقل یک کنترل مهندسی لازم در این اجرا ناموفق بوده است. این پاسخ یک گزارش مهندسی عادی است، نه خطای سرور.",
    UNVERIFIED_RULE_BLOCKED:
      "اجرای کامل طراحی به‌دلیل یک یا چند قاعده تأییدنشده، ورودی لازم یا محدودیت دامنه V1 مسدود شده است. این پاسخ نیز یک گزارش مهندسی عادی است.",
    NOT_FINALIZABLE:
      "گزارش از نظر قواعد نرم‌افزاری قابل نهایی‌سازی نیست. جزئیات مسدودکننده‌ها و کنترل‌های حل‌نشده را بررسی کنید.",
  };

  const README_SAMPLE = {
    bw_mm: "400",
    h_mm: "500",
    d_effective_mm: "435",
    clear_cover_mm: "40",
    fc_prime_mpa: "35",
    fy_mpa: "400",
    mu_nmm: "150000000",
    vu_n: "150000",
    aggregate_size_mm: "20",
    exposure: "NOT_EXPOSED",
    member_class: "BEAM",
    reinforcement_type: "LONGITUDINAL",
    support_type: "SIMPLE",
    anchorage_length_mm: "600",
    tie_diameter_mm: "10",
    tie_clear_spacing_mm: "100",
  };

  const NUMERIC_FIELDS = {
    bw_mm: { required: true, kind: "positive" },
    h_mm: { required: true, kind: "positive" },
    d_effective_mm: { required: false, kind: "positive" },
    clear_cover_mm: { required: true, kind: "positive" },
    stirrup_diameter_mm: { required: false, kind: "positive" },
    fc_prime_mpa: { required: true, kind: "positive" },
    fy_mpa: { required: true, kind: "positive" },
    fyt_mpa: { required: false, kind: "positive" },
    mu_nmm: { required: true, kind: "nonnegative" },
    vu_n: { required: true, kind: "nonnegative" },
    nu_n: { required: false, kind: "nonnegative" },
    aggregate_size_mm: { required: true, kind: "positive" },
    anchorage_length_mm: { required: false, kind: "positive" },
    stirrup_legs: { required: false, kind: "positive_integer" },
    stirrup_spacing_mm: { required: false, kind: "positive" },
    tie_diameter_mm: { required: false, kind: "positive" },
    tie_clear_spacing_mm: { required: false, kind: "positive" },
    tie_spacing_mm: { required: false, kind: "positive" },
    longitudinal_yield_strength_mpa: { required: false, kind: "positive" }
  };

  const SELECT_FIELDS = [
    "concrete_weight_class",
    "steel_grade",
    "coating_class",
    "exposure",
    "member_class",
    "reinforcement_type",
    "support_type",
  ];

  const BOOLEAN_FIELDS = ["is_bundled", "anchorage_confined", "top_bar_placement"];

  function h(tag, attrs, ...children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [key, value] of Object.entries(attrs)) {
        if (value === undefined || value === null || value === false) continue;
        if (key === "class") node.className = value;
        else if (key === "text") node.textContent = String(value);
        else if (key === "dataset" && typeof value === "object") {
          for (const [dataKey, dataValue] of Object.entries(value)) {
            if (dataValue !== undefined && dataValue !== null) {
              node.dataset[dataKey] = String(dataValue);
            }
          }
        } else if (value === true) node.setAttribute(key, "");
        else node.setAttribute(key, String(value));
      }
    }
    appendChildren(node, children);
    return node;
  }

  function appendChildren(parent, children) {
    for (const child of children) {
      if (child === undefined || child === null || child === false) continue;
      if (Array.isArray(child)) appendChildren(parent, child);
      else if (child instanceof Node) parent.appendChild(child);
      else parent.appendChild(document.createTextNode(String(child)));
    }
  }

  function clearNode(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function isQuantity(value) {
    return (
      value !== null &&
      typeof value === "object" &&
      !Array.isArray(value) &&
      Object.prototype.hasOwnProperty.call(value, "value") &&
      Object.prototype.hasOwnProperty.call(value, "unit") &&
      Object.keys(value).length === 2
    );
  }

  function formatNumber(value) {
    if (typeof value !== "number" || !Number.isFinite(value)) return MISSING;
    if (Object.is(value, -0)) value = 0;
    if (Number.isInteger(value)) return value.toLocaleString("en-US");
    const abs = Math.abs(value);
    if (abs !== 0 && (abs < 0.000001 || abs >= 1e15)) {
      return value.toExponential(8).replace(/\.?0+e/, "e");
    }
    return value.toLocaleString("en-US", {
      maximumFractionDigits: 8,
      useGrouping: true,
    });
  }

  function formatBoolean(value) {
    return value ? "بله (true)" : "خیر (false)";
  }

  function formatCompact(value) {
    if (value === null || value === undefined) return MISSING;
    if (isQuantity(value)) {
      if (value.value === null || value.value === undefined) {
        return `${MISSING}${value.unit ? ` (${value.unit})` : ""}`;
      }
      return `${formatNumber(value.value)} ${value.unit || ""}`.trim();
    }
    if (typeof value === "boolean") return formatBoolean(value);
    if (typeof value === "number") return formatNumber(value);
    if (typeof value === "string") return value === "" ? "(خالی)" : value;
    if (Array.isArray(value)) {
      return value.length === 0 ? "فهرست خالی" : `${value.length} مورد`;
    }
    if (typeof value === "object") return "ساختار چندفیلدی (جزئیات کامل را ببینید)";
    return String(value);
  }

  function appendAny(container, value, depth = 0) {
    if (value === null || value === undefined) {
      container.appendChild(h("span", { class: "muted", text: MISSING }));
      return;
    }
    if (isQuantity(value)) {
      const unitText = value.unit === undefined || value.unit === null ? "" : String(value.unit);
      if (value.value === null || value.value === undefined || value.value === "") {
        container.appendChild(h("span", { class: "muted", text: `${MISSING}${unitText ? ` (${unitText})` : ""}` }));
        return;
      }
      const text = `${formatNumber(Number(value.value))} ${unitText}`.trim();
      container.appendChild(h("span", { class: "inline-code", text }));
      return;
    }
    if (typeof value === "number") {
      container.appendChild(document.createTextNode(formatNumber(value)));
      return;
    }
    if (typeof value === "boolean") {
      container.appendChild(document.createTextNode(formatBoolean(value)));
      return;
    }
    if (typeof value === "string") {
      container.appendChild(document.createTextNode(value === "" ? "(خالی)" : value));
      return;
    }
    if (depth >= 8) {
      container.appendChild(h("span", { class: "muted", text: "عمق ساختار برای نمایش محدود شد." }));
      return;
    }
    if (Array.isArray(value)) {
      if (value.length === 0) {
        container.appendChild(h("span", { class: "muted", text: "فهرست خالی" }));
        return;
      }
      const list = h("ul", { class: "plain-list" });
      for (const item of value) {
        const li = h("li");
        appendAny(li, item, depth + 1);
        list.appendChild(li);
      }
      container.appendChild(list);
      return;
    }
    if (typeof value === "object") {
      const entries = Object.entries(value);
      if (entries.length === 0) {
        container.appendChild(h("span", { class: "muted", text: "شیء خالی" }));
        return;
      }
      const dl = h("dl", { class: "kv-grid" });
      for (const [key, entryValue] of entries) {
        dl.appendChild(h("dt", { text: labelForKey(key) }));
        const dd = h("dd");
        appendAny(dd, entryValue, depth + 1);
        dl.appendChild(dd);
      }
      container.appendChild(dl);
      return;
    }
    container.appendChild(document.createTextNode(String(value)));
  }

  function valueNode(value) {
    const span = h("span");
    appendAny(span, value);
    return span;
  }

  function labelForKey(key) {
    return KEY_LABELS[key] || key;
  }

  function statusMeta(code) {
    if (code === null || code === undefined || code === "") {
      return { fa: "نامشخص", tone: "muted" };
    }
    const key = String(code);
    return STATUS_META[key] || { fa: key, tone: "neutral" };
  }

  function statusBadge(code) {
    if (code === null || code === undefined || code === "") {
      return h("span", { class: "badge tone-muted" }, "نامشخص");
    }
    const key = String(code);
    const meta = statusMeta(key);
    const children = [];
    if (meta.fa && meta.fa !== key) {
      children.push(h("span", { text: meta.fa }));
    }
    children.push(h("code", { class: "badge-code", dir: "ltr", text: key }));
    return h("span", { class: `badge tone-${meta.tone}` }, ...children);
  }

  function booleanBadge(value, trueLabel = "بله", falseLabel = "خیر") {
    if (typeof value !== "boolean") {
      return h("span", { class: "badge tone-muted", text: MISSING });
    }
    return h("span", {
      class: `badge ${value ? "tone-pass" : "tone-fail"}`,
      text: `${value ? trueLabel : falseLabel} (${value ? "true" : "false"})`,
    });
  }

  function renderKV(entries) {
    const dl = h("dl", { class: "kv-grid" });
    for (const [label, value] of entries) {
      if (value === undefined) continue;
      dl.appendChild(h("dt", { text: label }));
      const dd = h("dd");
      if (value instanceof Node) dd.appendChild(value);
      else appendAny(dd, value);
      dl.appendChild(dd);
    }
    return dl;
  }

  function renderMetric(label, value, note) {
    const box = h("div", { class: "metric" });
    box.appendChild(h("span", { class: "metric-label", text: label }));
    const valueEl = h("span", { class: "metric-value" });
    if (value instanceof Node) valueEl.appendChild(value);
    else valueEl.textContent = formatCompact(value);
    box.appendChild(valueEl);
    if (note) box.appendChild(h("span", { class: "metric-note", text: note }));
    return box;
  }

  function detailsBlock(summaryText, children, open = false) {
    const details = h("details");
    if (open) details.setAttribute("open", "");
    details.appendChild(h("summary", { text: summaryText }));
    const box = h("div", { class: "details-box" });
    appendChildren(box, children);
    details.appendChild(box);
    return details;
  }

  function emptyInline(text) {
    return h("p", { class: "empty-inline", text });
  }

  function sectionHeading(title, note) {
    const heading = h("div", { class: "section-heading" });
    heading.appendChild(h("h2", { text: title }));
    if (note) heading.appendChild(h("span", { class: "section-note", text: note }));
    return heading;
  }

  function reportSection(title, note, children) {
    const section = h("section", { class: "report-section" });
    section.appendChild(sectionHeading(title, note));
    appendChildren(section, children);
    return section;
  }

  function subsection(title, children) {
    const sub = h("div", { class: "subsection" });
    sub.appendChild(h("h3", { text: title }));
    appendChildren(sub, children);
    return sub;
  }

  function focusElement(element) {
    if (!element) return;
    try {
      element.focus({ preventScroll: true });
    } catch (_error) {
      element.focus();
    }
    if (typeof element.scrollIntoView === "function") {
      element.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  function getControl(name) {
    return form.elements.namedItem(name);
  }

  function clearFieldErrors() {
    for (const name of Object.keys(FIELD_LABELS)) {
      const control = getControl(name);
      const errorEl = $(`${name}-error`);
      if (control) {
        control.removeAttribute("aria-invalid");
        control.removeAttribute("aria-describedby-error");
      }
      if (errorEl) {
        errorEl.textContent = "";
        errorEl.hidden = true;
      }
    }
  }

  function setFieldError(name, message) {
    const control = getControl(name);
    const errorEl = $(`${name}-error`);
    if (control) control.setAttribute("aria-invalid", "true");
    if (errorEl) {
      errorEl.textContent = message;
      errorEl.hidden = false;
    }
  }

  function hideFormError() {
    clearNode(formError);
    formError.hidden = true;
  }

  function showFormAlert(title, messages) {
    clearNode(formError);
    formError.appendChild(h("p", { class: "alert-title", text: title }));
    if (Array.isArray(messages) && messages.length > 0) {
      const list = h("ul");
      for (const message of messages.slice(0, 16)) {
        list.appendChild(h("li", { text: message }));
      }
      formError.appendChild(list);
      if (messages.length > 16) {
        formError.appendChild(h("p", { text: `و ${messages.length - 16} خطای دیگر.` }));
      }
    }
    formError.hidden = false;
  }

  function setLoading(isLoading) {
    state.isLoading = isLoading;
    submitBtn.disabled = isLoading;
    submitBtn.setAttribute("aria-busy", isLoading ? "true" : "false");
    form.setAttribute("aria-busy", isLoading ? "true" : "false");
    if (submitSpinner) submitSpinner.hidden = !isLoading;
  }

  function showResultsEmpty() {
    resultsEmpty.hidden = false;
    resultsLoading.hidden = true;
    resultsError.hidden = true;
    resultsContent.hidden = true;
  }

  function showLoadingState() {
    resultsEmpty.hidden = true;
    resultsLoading.hidden = false;
    resultsError.hidden = true;
    resultsContent.hidden = true;
  }

  function showResultsError(title, message) {
    resultsEmpty.hidden = true;
    resultsLoading.hidden = true;
    resultsError.hidden = false;
    resultsContent.hidden = true;
    resultsErrorTitle.textContent = title;
    resultsErrorMessage.textContent = message;
    state.result = null;
    reportMetaText.textContent = "";
    clearNode(resultBody);
  }

  function scrollToResults() {
    if (!resultsPanel) return;
    if (typeof resultsPanel.scrollIntoView === "function") {
      resultsPanel.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    try {
      resultsPanel.focus({ preventScroll: true });
    } catch (_error) {
      resultsPanel.focus();
    }
  }

  function showFormValidationFailure(messages, fieldErrors) {
    clearFieldErrors();
    if (fieldErrors instanceof Map) {
      for (const [field, message] of fieldErrors.entries()) {
        setFieldError(field, message);
      }
    }
    showFormAlert("ورودی‌های فرم نامعتبر است", messages);
    showResultsError(
      "ورودی‌های فرم نامعتبر است",
      "فیلدهای علامت‌گذاری‌شده در فرم را اصلاح کنید و دوباره «محاسبه و طراحی تیر» را بزنید."
    );
    scrollToResults();
    const firstInvalid = document.querySelector("[aria-invalid='true']");
    if (firstInvalid && typeof firstInvalid.focus === "function") {
      try {
        firstInvalid.focus({ preventScroll: true });
      } catch (_error) {
        firstInvalid.focus();
      }
    } else {
      focusElement(formError);
    }
    formError.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function parseNumericField(name, spec) {
    const control = getControl(name);
    if (!control) return { error: `کنترل فیلد ${FIELD_LABELS[name]} در فرم پیدا نشد.` };
    const raw = control.value;
    const trimmed = typeof raw === "string" ? raw.trim() : "";
    const label = FIELD_LABELS[name] || name;

    if (control.validity && control.validity.badInput) {
      return { field: name, error: `${label} باید یک عدد معتبر باشد.` };
    }
    if (trimmed === "") {
      if (spec.required) return { field: name, error: `${label} الزامی است و باید وارد شود.` };
      return { omitted: true };
    }
    if (!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(trimmed)) {
      return { field: name, error: `${label} باید یک عدد معتبر باشد.` };
    }
    const number = Number(trimmed);
    if (!Number.isFinite(number)) {
      return { field: name, error: `${label} باید یک عدد متناهی و معتبر باشد.` };
    }
    if (spec.kind === "positive" && !(number > 0)) {
      return { field: name, error: `${label} باید بزرگ‌تر از ۰ باشد.` };
    }
    if (spec.kind === "nonnegative" && !(number >= 0)) {
      return { field: name, error: `${label} باید بزرگ‌تر یا مساوی ۰ باشد.` };
    }
    if (spec.kind === "positive_integer") {
      if (!Number.isInteger(number)) {
        return { field: name, error: `${label} باید عدد صحیح باشد.` };
      }
      if (number < 1) {
        return { field: name, error: `${label} باید عدد صحیح بزرگ‌تر یا مساوی ۱ باشد.` };
      }
    }
    return { value: number };
  }

  function buildRequestPayload() {
    const payload = {};
    const messages = [];
    const fieldErrors = new Map();

    for (const [name, spec] of Object.entries(NUMERIC_FIELDS)) {
      const result = parseNumericField(name, spec);
      if (result.error) {
        if (!fieldErrors.has(result.field)) fieldErrors.set(result.field, result.error);
        messages.push(result.error);
        continue;
      }
      if (result.omitted) continue;
      payload[name] = result.value;
    }

    for (const name of SELECT_FIELDS) {
      const control = getControl(name);
      const label = FIELD_LABELS[name] || name;
      if (!control || typeof control.value !== "string" || control.value === "") {
        const message = `${label} باید یکی از گزینه‌های مجاز باشد.`;
        fieldErrors.set(name, message);
        messages.push(message);
        continue;
      }
      payload[name] = control.value;
    }

    for (const name of BOOLEAN_FIELDS) {
      const control = getControl(name);
      if (!control) {
        const message = `کنترل ${FIELD_LABELS[name] || name} در فرم پیدا نشد.`;
        fieldErrors.set(name, message);
        messages.push(message);
        continue;
      }
      payload[name] = Boolean(control.checked);
    }

    return { payload, messages, fieldErrors };
  }

  function fieldFromLocation(loc) {
    if (!Array.isArray(loc)) return null;
    for (let i = loc.length - 1; i >= 0; i -= 1) {
      const part = loc[i];
      if (typeof part === "string" && Object.prototype.hasOwnProperty.call(FIELD_LABELS, part)) {
        return part;
      }
    }
    return null;
  }

  function localizePydanticError(errorItem) {
    const type = String(errorItem && errorItem.type ? errorItem.type : "");
    const msg = String(errorItem && errorItem.msg ? errorItem.msg : "");
    const ctx = errorItem && errorItem.ctx && typeof errorItem.ctx === "object" ? errorItem.ctx : {};
    const field = fieldFromLocation(errorItem && errorItem.loc);
    const label = field ? FIELD_LABELS[field] : "مقدار";

    const valueErrorMap = [
      {
        needle: "d_effective_mm must be strictly less than h_mm",
        message: "عمق مؤثر باید کمتر از ارتفاع کل مقطع باشد.",
        fields: ["d_effective_mm"],
      },
      {
        needle: "stirrup_legs and stirrup_spacing_mm must be provided together",
        message: "تعداد ساق خاموت و فاصله طولی خاموت‌ها باید با هم وارد شوند.",
        fields: ["stirrup_legs", "stirrup_spacing_mm"],
      },
      {
        needle: "stirrup_diameter_mm is required when stirrup_legs and stirrup_spacing_mm are provided",
        message: "برای آرایش دستی خاموت‌ها، وارد کردن قطر خاموت نیز الزامی است.",
        fields: ["stirrup_diameter_mm", "stirrup_legs", "stirrup_spacing_mm"],
      },
      {
        needle: "tie_spacing_mm requires a manual stirrup layout",
        message: "فاصله مرکز‌به‌مرکز خاموت‌های عرضی فقط همراه با آرایش دستی کامل خاموت‌ها (قطر خاموت، تعداد ساق و فاصله طولی) قابل ورود است؛ برای طراحی خودکار این فیلد را خالی بگذارید.",
        fields: ["tie_spacing_mm", "stirrup_diameter_mm", "stirrup_legs", "stirrup_spacing_mm"],
      },
      {
        needle: "tie_spacing_mm must equal stirrup_spacing_mm",
        message: "فاصله مرکز‌به‌مرکز خاموت‌های عرضی باید با فاصله طولی آرایش دستی خاموت‌ها برابر باشد.",
        fields: ["tie_spacing_mm", "stirrup_spacing_mm"],
      },
      {
        needle: "tie_diameter_mm must equal stirrup_diameter_mm",
        message: "قطر خاموت عرضی تأمین‌شده باید با قطر آرایش دستی خاموت‌ها برابر باشد.",
        fields: ["tie_diameter_mm", "stirrup_diameter_mm"],
      },
      {
        needle: "anchorage_confined requires anchorage_length_mm",
        message: "برای فعال‌سازی گزینه مهار انتهای میلگرد، طول دسترس مهار در تکیه‌گاه باید وارد شود.",
        fields: ["anchorage_confined", "anchorage_length_mm"],
      },
    ];

    if (type === "value_error") {
      const mapped = valueErrorMap.find((item) => msg.indexOf(item.needle) !== -1);
      if (mapped) {
        return { field: mapped.fields[0], fields: mapped.fields, message: mapped.message };
      }
      return { field, fields: field ? [field] : [], message: "ترکیب مقادیر واردشده معتبر نیست." };
    }

    if (type === "missing") {
      return { field, fields: field ? [field] : [], message: `${label} الزامی است.` };
    }
    if (type === "extra_forbidden") {
      return { field: null, fields: [], message: "فیلد ناشناخته در درخواست مجاز نیست." };
    }
    if (type === "enum") {
      return {
        field,
        fields: field ? [field] : [],
        message: `${label} باید یکی از گزینه‌های مجاز باشد.`,
      };
    }
    if (type === "greater_than") {
      const bound = ctx.gt === 0 ? "۰" : formatNumber(Number(ctx.gt));
      return {
        field,
        fields: field ? [field] : [],
        message: `${label} باید بزرگ‌تر از ${bound} باشد.`,
      };
    }
    if (type === "greater_than_equal") {
      const bound = ctx.ge === 0 ? "۰" : formatNumber(Number(ctx.ge));
      return {
        field,
        fields: field ? [field] : [],
        message: `${label} باید بزرگ‌تر یا مساوی ${bound} باشد.`,
      };
    }
    if (type === "less_than") {
      const bound = ctx.lt === undefined ? "" : formatNumber(Number(ctx.lt));
      return {
        field,
        fields: field ? [field] : [],
        message: `${label} باید کمتر از ${bound} باشد.`,
      };
    }
    if (type === "less_than_equal") {
      const bound = ctx.le === undefined ? "" : formatNumber(Number(ctx.le));
      return {
        field,
        fields: field ? [field] : [],
        message: `${label} باید کمتر یا مساوی ${bound} باشد.`,
      };
    }
    if (type === "bool_type" || type === "bool_parsing") {
      return {
        field,
        fields: field ? [field] : [],
        message: `${label} باید مقدار منطقی واقعی (true یا false) باشد.`,
      };
    }
    if (
      type === "int_type" ||
      type === "int_parsing" ||
      type === "int_from_float" ||
      type === "float_type" ||
      type === "float_parsing" ||
      type === "finite_number" ||
      type === "decimal_type"
    ) {
      const numericSpec = field ? NUMERIC_FIELDS[field] : null;
      const wantsInteger = numericSpec
        ? numericSpec.kind === "positive_integer"
        : type.indexOf("int_") === 0;
      return {
        field,
        fields: field ? [field] : [],
        message: wantsInteger
          ? `${label} باید یک عدد صحیح معتبر (نوع عددی JSON) باشد.`
          : `${label} باید یک عدد معتبر (نوع عددی JSON، نه رشته) باشد.`,
      };
    }
    if (type === "string_type") {
      return {
        field,
        fields: field ? [field] : [],
        message: `${label} باید از نوع رشته معتبر باشد.`,
      };
    }
    if (type === "json_invalid" || type === "model_attributes_type" || type === "dict_type") {
      return { field: null, fields: [], message: "ساختار کلی درخواست JSON معتبر نیست." };
    }
    return {
      field,
      fields: field ? [field] : [],
      message: field
        ? `مقدار «${label}» معتبر نیست.`
        : "یکی از مقادیر ارسالی با طرح‌واره سرور سازگار نیست.",
    };
  }

  function handleValidationErrorResponse(body) {
    clearFieldErrors();
    hideFormError();
    const details = body && Array.isArray(body.detail) ? body.detail : [];
    const messages = [];
    const fieldErrors = new Map();
    const seen = new Set();

    for (const item of details) {
      const localized = localizePydanticError(item);
      if (!seen.has(localized.message)) {
        messages.push(localized.message);
        seen.add(localized.message);
      }
      for (const field of localized.fields || []) {
        if (field && !fieldErrors.has(field)) fieldErrors.set(field, localized.message);
      }
    }

    if (messages.length === 0) {
      messages.push("ورودی‌های ارسالی با طرح‌واره سرور سازگار نیستند. لطفاً مقادیر را بررسی کنید.");
    }

    clearFieldErrors();
    for (const [field, message] of fieldErrors.entries()) {
      setFieldError(field, message);
    }
    showFormAlert("درخواست توسط سرور رد شد (HTTP 422)", messages);
    showResultsError(
      "ورودی‌های ارسالی نامعتبر است",
      "سرور درخواست را به‌دلیل خطاهای اعتبارسنجی نپذیرفت. خطاهای مشخص‌شده در فرم را اصلاح کنید."
    );
    resultAnnouncer.textContent = "درخواست به‌دلیل خطاهای اعتبارسنجی رد شد.";
    const firstInvalid = document.querySelector("[aria-invalid='true']");
    if (firstInvalid && typeof firstInvalid.focus === "function") {
      try {
        firstInvalid.focus({ preventScroll: true });
      } catch (_error) {
        firstInvalid.focus();
      }
    }
    formError.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function resetFormErrors() {
    clearFieldErrors();
    hideFormError();
  }

  function fillSample() {
    resetFormErrors();
    form.reset();
    for (const [name, value] of Object.entries(README_SAMPLE)) {
      const control = getControl(name);
      if (control) control.value = value;
    }
    for (const name of BOOLEAN_FIELDS) {
      const control = getControl(name);
      if (control) control.checked = false;
    }
    showResultsEmpty();
    state.result = null;
    reportMetaText.textContent = "";
    clearNode(resultBody);
    const first = getControl("bw_mm");
    focusElement(first);
  }

  async function readJsonSafe(response) {
    try {
      return await response.json();
    } catch (_error) {
      return null;
    }
  }

  async function submitDesign() {
    if (state.isLoading) return;
    resetFormErrors();

    const built = buildRequestPayload();
    if (built.messages.length > 0) {
      showFormValidationFailure(built.messages, built.fieldErrors);
      return;
    }

    state.request = built.payload;
    state.result = null;
    setLoading(true);
    showLoadingState();
    scrollToResults();
    resultAnnouncer.textContent = "در حال اجرای موتور طراحی در سرور.";

    try {
      const response = await fetch("/api/design", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify(built.payload),
      });

      if (response.status === 422) {
        const body = await readJsonSafe(response);
        handleValidationErrorResponse(body);
        return;
      }

      if (!response.ok) {
        const body = await readJsonSafe(response);
        if (response.status >= 500) {
          showResultsError(
            "خطای داخلی سرور",
            `سرور در پردازش درخواست دچار خطا شد (کد HTTP ${response.status}). این خطا به‌معنای نتیجه مهندسی FAIL یا مسدود نیست؛ لطفاً بعداً دوباره تلاش کنید.`
          );
        } else {
          const detail = body && typeof body.detail === "string" ? body.detail : null;
          showResultsError(
            "درخواست ناموفق بود",
            detail
              ? `سرور درخواست را نپذیرفت (کد HTTP ${response.status}). لطفاً ورودی‌ها و سرویس را بررسی کنید.`
              : `سرور پاسخ ناموفق برگرداند (کد HTTP ${response.status}). لطفاً دوباره تلاش کنید.`
          );
        }
        resultAnnouncer.textContent = "خطا در دریافت پاسخ سرور.";
        return;
      }

      const payload = await readJsonSafe(response);
      if (
        !payload ||
        typeof payload !== "object" ||
        !payload.report ||
        typeof payload.report !== "object" ||
        Array.isArray(payload.report) ||
        typeof payload.text_report !== "string"
      ) {
        showResultsError(
          "پاسخ سرور ساختار مورد انتظار را ندارد",
          "پاسخ دریافتی شامل گزارش مهندسی معتبر و گزارش متنی نیست. لطفاً نسخه سرور و API را بررسی کنید."
        );
        resultAnnouncer.textContent = "پاسخ سرور نامعتبر بود.";
        return;
      }

      state.result = payload;
      hideFormError();
      renderReport(payload.report, payload.text_report);
      resultsEmpty.hidden = true;
      resultsLoading.hidden = true;
      resultsError.hidden = true;
      resultsContent.hidden = false;
      scrollToResults();
      const overall = payload.report.overall_status;
      resultAnnouncer.textContent = `گزارش طراحی دریافت شد. وضعیت کلی: ${overall === null || overall === undefined ? "نامشخص" : overall}.`;
    } catch (error) {
      const isNetwork = error instanceof TypeError;
      showResultsError(
        "ارتباط با سرور برقرار نشد",
        isNetwork
          ? "اتصال شبکه یا اجرای سرویس BeamGenius را بررسی کنید و دوباره تلاش کنید."
          : "در پردازش پاسخ سرور خطای غیرمنتظره رخ داد. لطفاً دوباره تلاش کنید."
      );
      resultAnnouncer.textContent = "ارتباط با سرور برقرار نشد.";
    } finally {
      setLoading(false);
    }
  }

  function downloadBlob(filename, content, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.rel = "noopener";
    link.style.display = "none";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function downloadJsonReport() {
    if (!state.result || !state.result.report) return;
    const schemaVersion = state.result.report.schema_version;
    const suffix = schemaVersion ? `-v${String(schemaVersion).replace(/[^0-9A-Za-z._-]/g, "_")}` : "";
    downloadBlob(
      `beamgenius-report${suffix}.json`,
      JSON.stringify(state.result.report, null, 2),
      "application/json;charset=utf-8"
    );
    resultAnnouncer.textContent = "گزارش JSON دانلود شد.";
  }

  function downloadTextReport() {
    if (!state.result || typeof state.result.text_report !== "string") return;
    downloadBlob(
      "beamgenius-report.txt",
      state.result.text_report,
      "text/plain;charset=utf-8"
    );
    resultAnnouncer.textContent = "گزارش متنی دانلود شد.";
  }

  function printReport() {
    if (!state.result) return;
    window.print();
  }

  function updateServiceStatus() {
    if (!serviceStatus) return;
    fetch("/api/health", { headers: { Accept: "application/json" } })
      .then((response) => {
        if (!response.ok) throw new Error("health check failed");
        return response.json();
      })
      .then((payload) => {
        if (payload && payload.status === "ok") {
          serviceStatus.textContent = `سرویس آماده است — طرح‌واره گزارش ${payload.report_schema_version || MISSING}`;
          serviceStatus.classList.remove("is-error");
          serviceStatus.classList.add("is-ok");
        } else {
          serviceStatus.textContent = "وضعیت سرویس نامشخص است";
          serviceStatus.classList.remove("is-ok");
          serviceStatus.classList.add("is-error");
        }
      })
      .catch(() => {
        serviceStatus.textContent = "سرویس در دسترس نیست";
        serviceStatus.classList.remove("is-ok");
        serviceStatus.classList.add("is-error");
      });
  }

  function rawCode(value) {
    const text = value === null || value === undefined || value === "" ? MISSING : String(value);
    return h("code", { class: "inline-code", dir: "ltr", text });
  }

  function callout(kind, title, children) {
    const box = h("div", { class: `callout callout-${kind}` });
    box.appendChild(h("span", { class: "callout-title", text: title }));
    appendChildren(box, children);
    return box;
  }

  function renderStepCard(step, title, subtitle) {
    const card = h("div", { class: "check-card" });
    const head = h("div", { class: "check-head" });
    const titleWrap = h("div");
    titleWrap.appendChild(h("div", { class: "check-title", text: title || "کنترل مهندسی" }));
    if (subtitle) titleWrap.appendChild(h("div", { class: "check-sub", text: subtitle }));
    head.appendChild(titleWrap);

    const badges = h("div", { class: "badge-row" });
    if (!step || typeof step !== "object") {
      badges.appendChild(statusBadge(null));
      head.appendChild(badges);
      card.appendChild(head);
      card.appendChild(emptyInline("داده گام ارزیابی برای این کنترل در گزارش موجود نیست."));
      return card;
    }

    badges.appendChild(statusBadge(step.status));
    if (step.evaluation_outcome !== undefined && step.evaluation_outcome !== null) {
      badges.appendChild(statusBadge(step.evaluation_outcome));
    }
    head.appendChild(badges);
    card.appendChild(head);

    if (step.rule_id) {
      const ruleLine = h("div", { class: "check-sub" });
      ruleLine.appendChild(document.createTextNode("شناسه قاعده: "));
      ruleLine.appendChild(rawCode(step.rule_id));
      if (step.clause_or_equation) {
        ruleLine.appendChild(document.createTextNode(" — بند/رابطه: "));
        ruleLine.appendChild(rawCode(step.clause_or_equation));
      }
      card.appendChild(ruleLine);
    }

    if (typeof step.message === "string" && step.message.trim() !== "") {
      card.appendChild(h("p", { class: "check-message", text: step.message }));
    }

    const summaryEntries = [];
    if (step.verification_status !== undefined) {
      summaryEntries.push(["وضعیت تأیید", rawCode(step.verification_status)]);
    }
    if (step.source_document !== undefined) {
      summaryEntries.push(["سند مبنا", step.source_document]);
    }
    if (step.pdf_page !== undefined || step.printed_page !== undefined) {
      const pageParts = [];
      if (step.pdf_page !== undefined) pageParts.push(`PDF: ${step.pdf_page === null ? MISSING : step.pdf_page}`);
      if (step.printed_page !== undefined) pageParts.push(`چاپی: ${step.printed_page === null ? MISSING : step.printed_page}`);
      summaryEntries.push(["صفحه", pageParts.join(" — ")]);
    }
    if (step.symbolic_formula !== undefined) {
      summaryEntries.push(["فرمول نمادین", rawCode(step.symbolic_formula)]);
    }
    if (step.unit !== undefined) {
      summaryEntries.push(["واحد", step.unit === null ? MISSING : rawCode(step.unit)]);
    }
    if (step.final_result !== undefined) {
      summaryEntries.push(["نتیجه نهایی", valueNode(step.final_result)]);
    }
    if (summaryEntries.length > 0) card.appendChild(renderKV(summaryEntries));

    card.appendChild(detailsBlock("جزئیات کامل داده گام", [valueNode(step)], false));
    return card;
  }

  function renderStepsTable(steps, emptyText) {
    if (!Array.isArray(steps) || steps.length === 0) {
      return emptyInline(emptyText || "گامی در گزارش ثبت نشده است.");
    }
    const scroll = h("div", { class: "table-scroll" });
    const table = h("table", { class: "data-table" });
    table.appendChild(h("caption", { class: "sr-only", text: "فهرست گام‌های ارزیابی" }));
    const thead = h("thead");
    const headRow = h("tr");
    for (const label of ["#", "شناسه قاعده", "وضعیت", "نتیجه ارزیابی", "نتیجه نهایی", "بند/رابطه", "جزئیات"]) {
      headRow.appendChild(h("th", { scope: "col", text: label }));
    }
    thead.appendChild(headRow);
    table.appendChild(thead);

    const tbody = h("tbody");
    steps.forEach((step, index) => {
      const row = h("tr");
      row.appendChild(h("td", { class: "num", text: String(index + 1) }));
      const ruleCell = h("td", { class: "ltr" });
      if (step && step.rule_id) ruleCell.appendChild(rawCode(step.rule_id));
      else ruleCell.textContent = MISSING;
      row.appendChild(ruleCell);

      const statusCell = h("td");
      statusCell.appendChild(statusBadge(step && step.status !== undefined ? step.status : null));
      row.appendChild(statusCell);

      const outcomeCell = h("td");
      if (step && step.evaluation_outcome !== undefined && step.evaluation_outcome !== null) {
        outcomeCell.appendChild(statusBadge(step.evaluation_outcome));
      } else {
        outcomeCell.textContent = MISSING;
      }
      row.appendChild(outcomeCell);

      row.appendChild(h("td", {
        class: "step-detail-cell",
        text: step && step.final_result !== undefined ? formatCompact(step.final_result) : MISSING,
      }));
      row.appendChild(h("td", {
        class: "step-detail-cell",
        text: step && step.clause_or_equation !== undefined && step.clause_or_equation !== null
          ? String(step.clause_or_equation)
          : MISSING,
      }));

      const detailCell = h("td", { class: "step-detail-cell" });
      detailCell.appendChild(detailsBlock("جزئیات گام", [valueNode(step)], false));
      row.appendChild(detailCell);
      tbody.appendChild(row);
    });
    table.appendChild(tbody);
    scroll.appendChild(table);
    return scroll;
  }

  function renderBlockerItem(blocker) {
    if (typeof blocker === "string") {
      const item = h("div", { class: "blocker-item" });
      item.appendChild(h("p", { class: "blocker-reason", text: blocker }));
      return item;
    }
    if (!blocker || typeof blocker !== "object") {
      return emptyInline(`مسدودکننده نامعتبر: ${formatCompact(blocker)}`);
    }
    const kindClass = String(blocker.kind || "").replace(/[^A-Za-z0-9_-]/g, "");
    const item = h("div", { class: `blocker-item${kindClass ? ` kind-${kindClass}` : ""}` });
    const head = h("div", { class: "blocker-head" });
    if (blocker.kind !== undefined) head.appendChild(statusBadge(blocker.kind));
    if (blocker.scope !== undefined) {
      const scopeWrap = h("span", { class: "badge tone-neutral" });
      scopeWrap.append(document.createTextNode("دامنه: "));
      scopeWrap.appendChild(rawCode(blocker.scope));
      head.appendChild(scopeWrap);
    }
    if (blocker.rule_id !== undefined && blocker.rule_id !== null) {
      const ruleWrap = h("span", { class: "badge tone-neutral" });
      ruleWrap.append(document.createTextNode("قاعده: "));
      ruleWrap.appendChild(rawCode(blocker.rule_id));
      head.appendChild(ruleWrap);
    }
    item.appendChild(head);

    const labelText = blocker.label !== undefined && blocker.label !== null
      ? String(blocker.label)
      : "مسدودکننده بدون برچسب";
    item.appendChild(h("div", { class: "blocker-label", text: labelText }));

    if (blocker.count !== undefined && blocker.count !== null) {
      item.appendChild(h("div", { class: "check-sub", text: `تعداد: ${formatCompact(blocker.count)}` }));
    }
    if (blocker.reason !== undefined && blocker.reason !== null && blocker.reason !== "") {
      item.appendChild(h("div", { class: "blocker-reason", text: String(blocker.reason) }));
    }
    item.appendChild(detailsBlock("داده کامل مسدودکننده", [valueNode(blocker)], false));
    return item;
  }

  function renderDiagnosticItem(diagnostic) {
    if (typeof diagnostic === "string") {
      const item = h("div", { class: "diagnostic-item" });
      item.appendChild(h("p", { class: "diagnostic-message", text: diagnostic }));
      return item;
    }
    if (!diagnostic || typeof diagnostic !== "object") {
      return emptyInline(`تشخیص نامعتبر: ${formatCompact(diagnostic)}`);
    }
    const item = h("div", { class: "diagnostic-item" });
    const head = h("div", { class: "diagnostic-head" });
    if (diagnostic.severity !== undefined) head.appendChild(statusBadge(diagnostic.severity));
    if (diagnostic.code !== undefined) {
      const codeWrap = h("span", { class: "badge tone-neutral" });
      codeWrap.appendChild(rawCode(diagnostic.code));
      head.appendChild(codeWrap);
    }
    if (diagnostic.title !== undefined) {
      head.appendChild(h("span", { class: "diagnostic-code", text: String(diagnostic.title) }));
    }
    item.appendChild(head);
    const messageText = diagnostic.message !== undefined
      ? String(diagnostic.message)
      : diagnostic.label !== undefined
        ? String(diagnostic.label)
        : null;
    if (messageText) item.appendChild(h("p", { class: "diagnostic-message", text: messageText }));
    item.appendChild(detailsBlock("داده کامل تشخیص", [valueNode(diagnostic)], false));
    return item;
  }

  function renderMessageList(items, emptyText) {
    if (!Array.isArray(items) || items.length === 0) return emptyInline(emptyText);
    const list = h("ul", { class: "plain-list" });
    for (const item of items) {
      const li = h("li");
      appendAny(li, item);
      list.appendChild(li);
    }
    return list;
  }

  function renderHero(report) {
    const overall = report.overall_status;
    const overallKey = overall === null || overall === undefined ? null : String(overall);
    const knownMeta = overallKey ? STATUS_META[overallKey] : null;
    const meta = statusMeta(overall);
    const hero = h("div", { class: `result-hero tone-${meta.tone}` });

    const top = h("div", { class: "hero-top" });
    const main = h("div", { class: "hero-main" });
    main.appendChild(h("span", { class: "eyebrow", text: "وضعیت کلی گزارش مهندسی" }));
    const statusLine = h("div", { class: "hero-status-line" });
    const statusFa = overallKey === null
      ? "نامشخص"
      : knownMeta
        ? knownMeta.fa
        : "وضعیت گزارش";
    statusLine.appendChild(h("span", { class: "hero-status-fa", text: statusFa }));
    if (overallKey !== null) {
      statusLine.appendChild(h("code", { class: "hero-status-code", dir: "ltr", text: overallKey }));
    }
    main.appendChild(statusLine);
    const description = overallKey && OVERALL_DESCRIPTIONS[overallKey]
      ? OVERALL_DESCRIPTIONS[overallKey]
      : overallKey
        ? "وضعیت کلی توسط موتور طراحی تعیین شده است؛ تفسیر آن را از توضیحات وضعیت پیشنهاد، نهایی‌سازی و کنترل‌ها بخوانید."
        : "وضعیت کلی در گزارش موجود نیست.";
    main.appendChild(h("p", { class: "hero-desc", text: description }));

    const recStatus = report.recommendation_status && typeof report.recommendation_status === "object"
      ? report.recommendation_status
      : null;
    const recBadges = h("div", { class: "badge-row" });
    if (recStatus) {
      recBadges.appendChild(statusBadge(recStatus.status));
      recBadges.appendChild(statusBadge(recStatus.construction_readiness));
    } else {
      recBadges.appendChild(statusBadge(null));
    }
    const badgeWrap = h("div", { class: "hero-status-line" });
    badgeWrap.appendChild(recBadges);
    main.appendChild(badgeWrap);
    top.appendChild(main);

    const recBox = h("div", { class: "hero-recommendation" });
    recBox.appendChild(h("span", { text: "پیشنهاد موتور طراحی" }));
    const recCandidate = report.recommended_candidate && typeof report.recommended_candidate === "object"
      ? report.recommended_candidate
      : null;
    recBox.appendChild(h("strong", {
      text: recCandidate && recCandidate.label !== undefined && recCandidate.label !== null
        ? String(recCandidate.label)
        : "بدون پیشنهاد",
    }));
    recBox.appendChild(h("small", {
      text: recStatus && recStatus.status !== undefined
        ? `وضعیت پیشنهاد: ${formatCompact(recStatus.status)}`
        : "وضعیت پیشنهاد در گزارش موجود نیست",
    }));
    top.appendChild(recBox);
    hero.appendChild(top);

    const metrics = h("div", { class: "metric-grid" });
    metrics.appendChild(renderMetric(
      "قابل نهایی‌سازی از نظر قواعد نرم‌افزاری",
      booleanBadge(report.is_finalizable, "بله", "خیر")
    ));
    metrics.appendChild(renderMetric(
      "وضعیت پیشنهاد",
      statusBadge(recStatus ? recStatus.status : null)
    ));
    metrics.appendChild(renderMetric(
      "دامنه نهایی‌سازی",
      recStatus && recStatus.finalization_scope !== undefined
        ? statusBadge(recStatus.finalization_scope)
        : h("span", { class: "muted", text: MISSING })
    ));
    metrics.appendChild(renderMetric(
      "آمادگی ساخت",
      recStatus && recStatus.construction_readiness !== undefined
        ? statusBadge(recStatus.construction_readiness)
        : h("span", { class: "muted", text: MISSING })
    ));
    metrics.appendChild(renderMetric(
      "تأیید مهار",
      booleanBadge(report.anchorage_verified, "تأییدشده", "تأییدنشده")
    ));
    metrics.appendChild(renderMetric(
      "تأیید ساخت‌پذیری کاندید پیشنهادی",
      recCandidate
        ? booleanBadge(recCandidate.constructability_verified, "تأییدشده", "تأییدنشده")
        : h("span", { class: "muted", text: MISSING })
    ));
    metrics.appendChild(renderMetric(
      "مساحت آرماتور لازم (as_design)",
      report.as_design !== undefined && report.as_design !== null
        ? valueNode(report.as_design)
        : h("span", { class: "muted", text: MISSING })
    ));
    metrics.appendChild(renderMetric(
      "تعداد کاندیدهای منطبق",
      report.compliant_candidate_count !== undefined && report.compliant_candidate_count !== null
        ? String(report.compliant_candidate_count)
        : MISSING
    ));
    hero.appendChild(metrics);

    const scopeP = h("p");
    scopeP.append("پاسخ HTTP 200 فقط یعنی سرور گزارش را تولید کرده است؛ موفقیت یا شکست مهندسی را ");
    scopeP.append(rawCode(overallKey === null ? MISSING : overallKey));
    scopeP.append(" و سایر وضعیت‌ها تعیین می‌کنند. ");
    scopeP.append("«نهایی‌سازی» در این گزارش محدود به ");
    scopeP.append(rawCode(recStatus && recStatus.finalization_scope !== undefined
      ? recStatus.finalization_scope
      : MISSING));
    scopeP.append(" است و «آمادگی ساخت» با مقدار ");
    scopeP.append(rawCode(recStatus && recStatus.construction_readiness !== undefined
      ? recStatus.construction_readiness
      : MISSING));
    scopeP.append(" به‌عنوان یک موضوع جداگانه گزارش می‌شود.");
    const constructionP = h("p");
    constructionP.append("این صفحه تأییدیه ساخت‌پذیری، مجوز ساخت یا جایگزینی برای بازبینی مهندس ذی‌صلاح صادر نمی‌کند. ");
    if (recCandidate) {
      constructionP.append("مقدار constructability_verified کاندید پیشنهادی: ");
      constructionP.append(rawCode(String(recCandidate.constructability_verified)));
      constructionP.append(".");
    } else {
      constructionP.append("کاندید پیشنهادی ثبت نشده است و تأیید ساخت‌پذیری برای آن در دسترس نیست.");
    }
    hero.appendChild(callout("info", "تفکیک نهایی‌سازی قواعد نرم‌افزاری از آمادگی ساخت", [scopeP, constructionP]));

    const warningLines = [];
    if (report.is_finalizable === false) {
      warningLines.push("این گزارش از نظر قواعد نرم‌افزاری قابل نهایی‌سازی نیست؛ مسدودکننده‌ها و کنترل‌های حل‌نشده را بررسی کنید.");
    }
    if (overallKey === "FAIL") {
      warningLines.push("وضعیت کلی FAIL است؛ حداقل یک کنترل مهندسی لازم ناموفق بوده است.");
    }
    if (overallKey === "UNVERIFIED_RULE_BLOCKED") {
      warningLines.push("وضعیت کلی UNVERIFIED_RULE_BLOCKED است؛ بخشی از طراحی به‌دلیل قاعده تأییدنشده، ورودی لازم یا دامنه V1 مسدود شده است.");
    }
    if (recStatus && recStatus.is_provisional === true) {
      warningLines.push("پیشنهاد ارائه‌شده موقت (PROVISIONAL) است و طراحی نهایی‌شده یا آماده ساخت محسوب نمی‌شود.");
    }
    const blockerCount = report.finalization && typeof report.finalization === "object"
      ? report.finalization.blocker_count
      : undefined;
    if (blockerCount !== undefined && blockerCount !== null && Number(blockerCount) > 0) {
      warningLines.push(`تعداد مسدودکننده‌های نهایی‌سازی ثبت‌شده: ${formatCompact(blockerCount)}.`);
    }
    if (warningLines.length > 0) {
      const warningList = h("ul");
      for (const line of warningLines) warningList.appendChild(h("li", { text: line }));
      hero.appendChild(callout("warning", "هشدار تفسیر گزارش", [warningList]));
    }

    return hero;
  }

  function renderFinalizationSection(report) {
    const children = [];
    const fin = report.finalization && typeof report.finalization === "object"
      ? report.finalization
      : null;
    const recStatus = report.recommendation_status && typeof report.recommendation_status === "object"
      ? report.recommendation_status
      : null;

    if (fin) {
      children.push(renderKV([
        ["قابل نهایی‌سازی", booleanBadge(fin.is_finalizable, "بله", "خیر")],
        ["تعداد مسدودکننده‌ها", fin.blocker_count !== undefined && fin.blocker_count !== null ? String(fin.blocker_count) : MISSING],
        ["یادداشت نهایی‌سازی", fin.note !== undefined && fin.note !== null ? String(fin.note) : MISSING],
      ]));
      if (Array.isArray(fin.blockers) && fin.blockers.length > 0) {
        children.push(subsection("مسدودکننده‌های نهایی‌سازی", fin.blockers.map(renderBlockerItem)));
      } else {
        children.push(emptyInline("هیچ مسدودکننده نهایی‌سازی در گزارش ثبت نشده است. نبود مسدودکننده به‌تنهایی به‌معنای آمادگی ساخت نیست."));
      }
      children.push(detailsBlock("داده کامل بخش نهایی‌سازی", [valueNode(fin)], false));
    } else {
      children.push(emptyInline("بخش finalization در گزارش موجود نیست."));
    }

    if (recStatus) {
      const statusEntries = [];
      if (recStatus.status !== undefined) statusEntries.push(["وضعیت", statusBadge(recStatus.status)]);
      if (recStatus.is_provisional !== undefined) statusEntries.push(["موقت است", booleanBadge(recStatus.is_provisional)]);
      if (recStatus.is_finalizable !== undefined) statusEntries.push(["قابل نهایی‌سازی (این پیشنهاد)", booleanBadge(recStatus.is_finalizable)]);
      if (recStatus.finalization_scope !== undefined) statusEntries.push(["دامنه نهایی‌سازی", rawCode(recStatus.finalization_scope)]);
      if (recStatus.construction_readiness !== undefined) statusEntries.push(["آمادگی ساخت", statusBadge(recStatus.construction_readiness)]);
      if (recStatus.status_meaning !== undefined) statusEntries.push(["معنای وضعیت", recStatus.status_meaning === null ? MISSING : String(recStatus.status_meaning)]);
      if (recStatus.reason !== undefined) statusEntries.push(["دلیل", recStatus.reason === null ? MISSING : String(recStatus.reason)]);
      if (recStatus.note !== undefined) statusEntries.push(["یادداشت", recStatus.note === null ? MISSING : String(recStatus.note)]);
      if (recStatus.scope_note !== undefined) statusEntries.push(["یادداشت دامنه", recStatus.scope_note === null ? MISSING : String(recStatus.scope_note)]);
      if (recStatus.unresolved_checks !== undefined) statusEntries.push(["کنترل‌های حل‌نشده", valueNode(recStatus.unresolved_checks)]);
      if (recStatus.run_unresolved_checks_by_scope !== undefined) {
        statusEntries.push(["کنترل‌های حل‌نشده بر حسب دامنه", valueNode(recStatus.run_unresolved_checks_by_scope)]);
      }
      if (recStatus.enumeration_blocker_count !== undefined) {
        statusEntries.push([
          "تعداد مسدودکننده‌های شمارش",
          recStatus.enumeration_blocker_count === null ? MISSING : String(recStatus.enumeration_blocker_count),
        ]);
      }
      if (recStatus.enumeration_blockers !== undefined) {
        statusEntries.push(["مسدودکننده‌های شمارش", valueNode(recStatus.enumeration_blockers)]);
      }

      children.push(subsection("وضعیت و دامنه پیشنهاد", [
        renderKV(statusEntries),
        detailsBlock(
          "داده کامل recommendation_status",
          [valueNode(recStatus)],
          false
        ),
      ]));
    } else {
      children.push(subsection("وضعیت و دامنه پیشنهاد", [
        emptyInline("بخش recommendation_status در گزارش موجود نیست."),
      ]));
    }

    return reportSection(
      "نهایی‌سازی، مسدودکننده‌ها و دامنه گزارش",
      "نهایی‌شدن قواعد نرم‌افزاری با آمادگی ساخت یکسان نیست.",
      children
    );
  }

  function renderRecommendationSection(report) {
    const children = [];
    const recCandidate = report.recommended_candidate && typeof report.recommended_candidate === "object"
      ? report.recommended_candidate
      : null;

    if (report.as_design !== undefined) {
      children.push(renderKV([
        ["مساحت آرماتور لازم (as_design)", report.as_design === null ? MISSING : valueNode(report.as_design)],
        ["کاندید پیشنهادی", recCandidate
          ? h("strong", { dir: "ltr", text: recCandidate.label !== undefined ? String(recCandidate.label) : MISSING })
          : MISSING],
      ]));
    }

    if (recCandidate) {
      const entries = [];
      if (recCandidate.target_area !== undefined) entries.push(["مساحت هدف", valueNode(recCandidate.target_area)]);
      if (recCandidate.total_area !== undefined) entries.push(["مساحت کل تأمین‌شده", valueNode(recCandidate.total_area)]);
      if (recCandidate.excess_area !== undefined) entries.push(["مساحت مازاد", valueNode(recCandidate.excess_area)]);
      if (recCandidate.total_bar_count !== undefined) entries.push(["تعداد کل میلگردها", String(recCandidate.total_bar_count)]);
      if (recCandidate.constructability_verified !== undefined) {
        entries.push([
          "تأیید ساخت‌پذیری",
          booleanBadge(recCandidate.constructability_verified, "تأییدشده", "تأییدنشده"),
        ]);
      }
      if (recCandidate.groups !== undefined) {
        entries.push(["گروه‌های میلگرد", valueNode(recCandidate.groups)]);
      }
      children.push(subsection("کاندید پیشنهادی", [
        renderKV(entries),
        detailsBlock("داده کامل کاندید پیشنهادی", [valueNode(recCandidate)], false),
      ]));
    } else {
      const recStatus = report.recommendation_status && typeof report.recommendation_status === "object"
        ? report.recommendation_status
        : null;
      const reason = recStatus && recStatus.reason ? ` دلیل گزارش‌شده: ${recStatus.reason}` : "";
      children.push(subsection("کاندید پیشنهادی", [
        emptyInline(`کاندید پیشنهادی در این گزارش ثبت نشده است.${reason}`),
      ]));
    }

    const rationale = report.selection_rationale && typeof report.selection_rationale === "object"
      ? report.selection_rationale
      : null;
    if (rationale) {
      const summary = [];
      if (rationale.policy_id !== undefined) summary.push(["شناسه سیاست", rawCode(rationale.policy_id)]);
      if (rationale.selected_label !== undefined) summary.push(["برچسب انتخاب‌شده", rawCode(rationale.selected_label)]);
      if (rationale.compliant_candidate_count !== undefined) summary.push(["کاندیدهای منطبق", String(rationale.compliant_candidate_count)]);
      if (rationale.total_candidate_count !== undefined) summary.push(["کل کاندیدها", String(rationale.total_candidate_count)]);
      if (rationale.selected_total_area !== undefined) summary.push(["مساحت انتخاب‌شده", valueNode(rationale.selected_total_area)]);
      if (rationale.selected_excess_area !== undefined) summary.push(["مساحت مازاد انتخاب‌شده", valueNode(rationale.selected_excess_area)]);
      if (rationale.runner_up_label !== undefined) summary.push(["گزینه دوم", rawCode(rationale.runner_up_label)]);
      if (rationale.selection_margin !== undefined) summary.push(["حاشیه انتخاب", valueNode(rationale.selection_margin)]);
      if (rationale.decided_by_tie_break !== undefined) summary.push(["تعیین با شکست تساوی", booleanBadge(rationale.decided_by_tie_break)]);
      children.push(subsection("مبنای انتخاب", [
        renderKV(summary),
        detailsBlock("جزئیات کامل مبنای انتخاب", [valueNode(rationale)], false),
      ]));
    } else {
      children.push(subsection("مبنای انتخاب", [
        emptyInline("مبنای انتخاب (selection_rationale) در این گزارش موجود نیست."),
      ]));
    }

    return reportSection(
      "پیشنهاد، مساحت آرماتور و مبنای انتخاب",
      "همه مقادیر از فیلدهای گزارش سرور خوانده می‌شوند.",
      children
    );
  }

  const CHECK_LABELS = {
    longitudinal_clear_spacing: "فاصله آزاد طولی میلگردها",
    concrete_cover: "پوشش بتن",
    flexural_capacity: "ظرفیت خمشی",
    minimum_flexural_reinforcement: "حداقل آرماتور خمشی",
    flexural_extension_at_candidate_development_length: "امتداد خمشی در طول توسعه کاندید",
    rect_tie_unrestrained_bar_spacing: "فاصله میلگرد بدون مهار جانبی (خاموت مستطیلی)",
    development_length: "طول توسعه (مهاری) کششی",
    support_anchorage: "مهار در تکیه‌گاه",
  };

  function checkTitle(name) {
    if (!name) return "کنترل مهندسی";
    return CHECK_LABELS[name] || String(name);
  }

  function renderCandidateCard(candidate, pcc, isRecommended) {
    const card = h("div", {
      class: `candidate-card${isRecommended ? " is-recommended" : ""}`,
    });
    const head = h("div", { class: "candidate-head" });
    const label = candidate && candidate.label !== undefined && candidate.label !== null
      ? String(candidate.label)
      : MISSING;
    head.appendChild(h("span", { class: "candidate-label", text: label }));
    const badges = h("div", { class: "badge-row" });
    if (isRecommended) badges.appendChild(h("span", { class: "badge tone-pass", text: "پیشنهاد موتور" }));
    if (candidate && candidate.constructability_verified !== undefined) {
      badges.appendChild(booleanBadge(candidate.constructability_verified, "تأییدشده", "تأییدنشده"));
    }
    head.appendChild(badges);
    card.appendChild(head);

    if (candidate && Array.isArray(candidate.groups) && candidate.groups.length > 0) {
      const groups = h("div", { class: "candidate-groups" });
      for (const group of candidate.groups) {
        if (!group || typeof group !== "object") {
          groups.appendChild(h("span", { text: formatCompact(group) }));
          continue;
        }
        const parts = [];
        if (group.bar_count !== undefined) parts.push(`${formatCompact(group.bar_count)} ×`);
        if (group.bar_diameter_mm !== undefined) parts.push(`Φ${formatCompact(group.bar_diameter_mm)}`);
        if (group.layer_index !== undefined) parts.push(`لایه ${formatCompact(group.layer_index)}`);
        if (group.total_area_mm2 !== undefined) parts.push(`مساحت ${formatCompact(group.total_area_mm2)} mm^2`);
        if (group.centroid_from_tension_face_mm !== undefined && group.centroid_from_tension_face_mm !== null) {
          parts.push(`مرکز از سطح کششی ${formatCompact(group.centroid_from_tension_face_mm)} mm`);
        }
        groups.appendChild(h("span", { text: parts.join(" — ") || formatCompact(group) }));
      }
      card.appendChild(groups);
    }

    if (candidate) {
      const metricEntries = [];
      if (candidate.total_bar_count !== undefined) metricEntries.push(["تعداد کل میلگردها", String(candidate.total_bar_count)]);
      if (candidate.total_area !== undefined) metricEntries.push(["مساحت کل", valueNode(candidate.total_area)]);
      if (candidate.target_area !== undefined) metricEntries.push(["مساحت هدف", valueNode(candidate.target_area)]);
      if (candidate.excess_area !== undefined) metricEntries.push(["مساحت مازاد", valueNode(candidate.excess_area)]);
      if (candidate.constructability_verified !== undefined) {
        metricEntries.push([
          "تأیید ساخت‌پذیری",
          booleanBadge(candidate.constructability_verified, "تأییدشده", "تأییدنشده"),
        ]);
      }
      if (candidate.index !== undefined) metricEntries.push(["شماره کاندید", String(candidate.index)]);
      if (metricEntries.length > 0) card.appendChild(renderKV(metricEntries));
      card.appendChild(detailsBlock("داده کامل کاندید", [valueNode(candidate)], false));
    }

    if (pcc && typeof pcc === "object") {
      const pccEntries = [];
      if (pcc.is_compliant !== undefined) pccEntries.push(["منطبق است (is_compliant)", booleanBadge(pcc.is_compliant)]);
      if (pcc.eligible_for_recommendation !== undefined) {
        pccEntries.push(["واجد شرایط پیشنهاد", booleanBadge(pcc.eligible_for_recommendation)]);
      }
      if (pcc.block_reason !== undefined) {
        pccEntries.push(["دلیل مسدودسازی", pcc.block_reason === null || pcc.block_reason === "" ? MISSING : String(pcc.block_reason)]);
      }
      if (pcc.recommendation_ineligibility_reason !== undefined) {
        pccEntries.push([
          "دلیل عدم واجد شرایط بودن برای پیشنهاد",
          pcc.recommendation_ineligibility_reason === null || pcc.recommendation_ineligibility_reason === ""
            ? MISSING
            : String(pcc.recommendation_ineligibility_reason),
        ]);
      }
      if (pccEntries.length > 0) card.appendChild(renderKV(pccEntries));

      const checks = Array.isArray(pcc.checks) ? pcc.checks : [];
      const checksBox = h("div", { class: "check-list" });
      if (checks.length === 0) {
        checksBox.appendChild(emptyInline("کنترلی برای این کاندید در گزارش ثبت نشده است."));
      } else {
        for (const check of checks) {
          if (!check || typeof check !== "object") {
            checksBox.appendChild(renderStepCard(null, "کنترل نامعتبر"));
            continue;
          }
          const title = checkTitle(check.name);
          const subtitle = check.name ? `نام کنترل در گزارش: ${check.name}` : "نام کنترل در گزارش موجود نیست";
          checksBox.appendChild(renderStepCard(check.step, title, subtitle));
        }
      }
      card.appendChild(detailsBlock(
        `کنترل‌های این کاندید (${checks.length} مورد)`,
        [checksBox],
        Boolean(isRecommended)
      ));
    } else {
      card.appendChild(emptyInline("داده per_candidate_checks برای این کاندید در گزارش موجود نیست."));
    }

    return card;
  }

  function renderCandidatesAndChecksSection(report) {
    const children = [];

    const summary = report.checks_summary && typeof report.checks_summary === "object"
      ? report.checks_summary
      : null;
    if (summary) {
      const entries = [];
      const preferredOrder = ["PASS", "FAIL", "NOT_EVALUATED", "UNVERIFIED_RULE_BLOCKED"];
      const keys = Object.keys(summary);
      keys.sort((a, b) => {
        const ai = preferredOrder.indexOf(a);
        const bi = preferredOrder.indexOf(b);
        if (ai === -1 && bi === -1) return a.localeCompare(b);
        if (ai === -1) return 1;
        if (bi === -1) return -1;
        return ai - bi;
      });
      for (const key of keys) {
        const value = summary[key];
        entries.push([
          checkTitle(key),
          h("span", { class: "badge-row" },
            statusBadge(key),
            h("strong", { text: value === null || value === undefined ? MISSING : String(value) })
          ),
        ]);
      }
      children.push(subsection("خلاصه کنترل‌ها", [
        renderKV(entries),
        h("p", {
          class: "section-note",
          text: "این شمارش مجموع کنترل‌های همه کاندیدهای بررسی‌شده در گزارش است؛ ممکن است شامل کنترل‌های کاندیدهای ردشده نیز باشد و جایگزین وضعیت کلی گزارش یا وضعیت کاندید پیشنهادی نمی‌شود.",
        }),
      ]));
    } else {
      children.push(subsection("خلاصه کنترل‌ها", [emptyInline("بخش checks_summary در گزارش موجود نیست.")]));
    }

    const verdictEntries = [];
    verdictEntries.push([
      "حکم کنترل (check_verdict)",
      report.check_verdict !== undefined && report.check_verdict !== null
        ? statusBadge(report.check_verdict)
        : h("span", { class: "muted", text: MISSING }),
    ]);
    verdictEntries.push([
      "دلیل حکم کنترل",
      report.check_verdict_reason !== undefined && report.check_verdict_reason !== null
        ? String(report.check_verdict_reason)
        : MISSING,
    ]);
    children.push(subsection("حکم کنترل", [renderKV(verdictEntries)]));

    const candidatesRaw = report.candidates;
    const candidateItems = Array.isArray(candidatesRaw)
      ? candidatesRaw
      : candidatesRaw && Array.isArray(candidatesRaw.items)
        ? candidatesRaw.items
        : null;
    const candidateCount = candidatesRaw && !Array.isArray(candidatesRaw) && candidatesRaw.count !== undefined
      ? candidatesRaw.count
      : candidateItems
        ? candidateItems.length
        : null;
    const pccList = Array.isArray(report.per_candidate_checks) ? report.per_candidate_checks : [];
    const pccByIndex = new Map();
    const pccByLabel = new Map();
    for (const pcc of pccList) {
      if (!pcc || typeof pcc !== "object") continue;
      if (pcc.index !== undefined && pcc.index !== null) pccByIndex.set(String(pcc.index), pcc);
      if (pcc.candidate_label !== undefined && pcc.candidate_label !== null && !pccByLabel.has(String(pcc.candidate_label))) {
        pccByLabel.set(String(pcc.candidate_label), pcc);
      }
    }

    const recLabel = report.recommended_candidate && report.recommended_candidate.label !== undefined
      ? String(report.recommended_candidate.label)
      : null;
    const usedPcc = new Set();

    const candidateWrap = h("div");
    candidateWrap.appendChild(h("p", {
      class: "section-note",
      text: `تعداد کل کاندیدهای گزارش‌شده: ${candidateCount === null ? MISSING : formatCompact(candidateCount)} — تعداد کاندیدهای منطبق: ${
        report.compliant_candidate_count === undefined || report.compliant_candidate_count === null
          ? MISSING
          : formatCompact(report.compliant_candidate_count)
      }`,
    }));

    if (!candidateItems || candidateItems.length === 0) {
      candidateWrap.appendChild(emptyInline("هیچ کاندیدی در گزارش ثبت نشده است."));
    } else {
      const grid = h("div", { class: "candidate-grid" });
      candidateItems.forEach((candidate, position) => {
        if (!candidate || typeof candidate !== "object") {
          grid.appendChild(renderCandidateCard({ label: formatCompact(candidate) }, null, false));
          return;
        }
        let pcc = null;
        const indexKey = candidate.index !== undefined && candidate.index !== null
          ? String(candidate.index)
          : String(position);
        if (pccByIndex.has(indexKey) && !usedPcc.has(pccByIndex.get(indexKey))) {
          pcc = pccByIndex.get(indexKey);
        } else if (candidate.label !== undefined && pccByLabel.has(String(candidate.label))) {
          const candidatePcc = pccByLabel.get(String(candidate.label));
          if (!usedPcc.has(candidatePcc)) pcc = candidatePcc;
        }
        if (pcc) usedPcc.add(pcc);
        const isRecommended = recLabel !== null && candidate.label !== undefined && String(candidate.label) === recLabel;
        grid.appendChild(renderCandidateCard(candidate, pcc, isRecommended));
      });
      candidateWrap.appendChild(grid);
    }

    const unmatched = pccList.filter((pcc) => pcc && !usedPcc.has(pcc));
    if (unmatched.length > 0) {
      const unmatchedWrap = h("div");
      unmatchedWrap.appendChild(emptyInline("کنترل‌های کاندیدهایی که کارت متناظر در فهرست candidates ندارند:"));
      for (const pcc of unmatched) {
        unmatchedWrap.appendChild(renderCandidateCard(
          { label: pcc.candidate_label !== undefined ? pcc.candidate_label : MISSING },
          pcc,
          false
        ));
      }
      candidateWrap.appendChild(unmatchedWrap);
    }

    children.push(subsection("کاندیدها و کنترل‌های هر کاندید", [candidateWrap]));
    children.push(detailsBlock(
      "داده کامل فهرست کاندیدها و per_candidate_checks",
      [renderKV([
        ["candidates", valueNode(candidatesRaw === undefined ? null : candidatesRaw)],
        ["per_candidate_checks", valueNode(report.per_candidate_checks === undefined ? null : report.per_candidate_checks)],
      ])],
      false
    ));

    return reportSection(
      "کنترل‌ها، خلاصه وضعیت و کاندیدها",
      "وضعیت هر کنترل و هر کاندید عیناً از گزارش سرور نمایش داده می‌شود.",
      children
    );
  }

  function renderShearSection(report) {
    const shear = report.shear && typeof report.shear === "object" ? report.shear : null;
    if (!shear) {
      return reportSection("طراحی برشی", null, [
        emptyInline("بخش shear در گزارش موجود نیست."),
      ]);
    }
    const children = [];

    if (shear.is_shear_design_requested === false) {
      children.push(callout("info", "طراحی برشی درخواست نشده است", [
        h("p", {
          text: "در این اجرا طراحی/کنترل برشی درخواست نشده است؛ مقادیر موجود به‌صورت عیناً گزارش‌شده نمایش داده می‌شوند و مقدار null به صفر تبدیل نمی‌شود.",
        }),
      ]));
    }

    const entries = [];
    entries.push(["طراحی برشی درخواست شده است", shear.is_shear_design_requested !== undefined
      ? booleanBadge(shear.is_shear_design_requested)
      : MISSING]);
    entries.push(["منطبق با برش (shear_compliant)", shear.shear_compliant !== undefined
      ? booleanBadge(shear.shear_compliant)
      : MISSING]);
    entries.push(["وضعیت انطباق برشی", statusBadge(shear.shear_compliant_status)]);
    entries.push(["Av/s لازم", shear.required_av_over_s !== undefined ? valueNode(shear.required_av_over_s) : MISSING]);
    entries.push(["حداقل Av/s", shear.minimum_av_over_s !== undefined ? valueNode(shear.minimum_av_over_s) : MISSING]);
    entries.push(["حداکثر فاصله مجاز s_max", shear.s_max !== undefined ? valueNode(shear.s_max) : MISSING]);
    entries.push(["خاموت‌های تأمین‌شده", shear.provided_stirrups !== undefined ? valueNode(shear.provided_stirrups) : MISSING]);
    entries.push([
      "قطر مؤثر خاموت تأمین‌شده",
      shear.effective_provided_tie_diameter_mm !== undefined
        ? valueNode(shear.effective_provided_tie_diameter_mm)
        : MISSING,
    ]);
    entries.push([
      "فاصله مؤثر خاموت تأمین‌شده",
      shear.effective_provided_spacing_s_mm !== undefined
        ? valueNode(shear.effective_provided_spacing_s_mm)
        : MISSING,
    ]);
    children.push(subsection("خلاصه وضعیت برش", [renderKV(entries)]));

    if (shear.stirrup_selection !== undefined && shear.stirrup_selection !== null && typeof shear.stirrup_selection === "object") {
      const sel = shear.stirrup_selection;
      const selEntries = [];
      if (sel.selected !== undefined) selEntries.push(["خاموت انتخاب‌شده", valueNode(sel.selected)]);
      if (sel.status !== undefined) selEntries.push(["وضعیت انتخاب", statusBadge(sel.status)]);
      if (sel.ranking_rule !== undefined) selEntries.push(["قاعده رتبه‌بندی", sel.ranking_rule === null ? MISSING : String(sel.ranking_rule)]);
      if (sel.evaluations !== undefined) selEntries.push(["ارزیابی‌ها", valueNode(sel.evaluations)]);
      children.push(subsection("انتخاب خاموت", [
        renderKV(selEntries),
        detailsBlock("داده کامل stirrup_selection", [valueNode(sel)], false),
      ]));
    } else if (shear.stirrup_selection === null) {
      children.push(subsection("انتخاب خاموت", [
        emptyInline("stirrup_selection برابر null است؛ انتخاب خاموتی در این اجرا ثبت نشده است."),
      ]));
    }

    children.push(subsection("گام‌های طراحی برشی", [
      renderStepsTable(shear.steps, "گام طراحی برشی در گزارش ثبت نشده است."),
    ]));

    const shearDiagnostics = Array.isArray(shear.diagnostics) ? shear.diagnostics : [];
    children.push(subsection("تشخیص‌های برش", [
      shearDiagnostics.length > 0
        ? shearDiagnostics.map(renderDiagnosticItem)
        : emptyInline("تشخیصی برای بخش برش ثبت نشده است."),
    ]));

    if (shear.domain !== undefined) {
      children.push(subsection("دامنه محاسبات برش", [
        detailsBlock("داده کامل shear.domain", [valueNode(shear.domain)], false),
      ]));
    }

    children.push(detailsBlock("داده کامل بخش shear", [valueNode(shear)], false));

    return reportSection(
      "طراحی و کنترل برشی",
      "وضعیت‌ها و مقادیر برشی عیناً از گزارش سرور خوانده می‌شوند.",
      children
    );
  }

  function renderAnchorageCase(caseItem) {
    if (!caseItem || typeof caseItem !== "object") {
      return emptyInline(`مورد مهار نامعتبر: ${formatCompact(caseItem)}`);
    }
    const card = h("div", { class: "check-card" });
    const head = h("div", { class: "check-head" });
    const title = h("div", { class: "check-title" });
    title.appendChild(h("span", { dir: "ltr", text: caseItem.case !== undefined ? String(caseItem.case) : MISSING }));
    head.appendChild(title);
    const badges = h("div", { class: "badge-row" });
    if (caseItem.is_verifiable !== undefined) {
      badges.appendChild(booleanBadge(caseItem.is_verifiable, "قابل بررسی", "غیرقابل بررسی"));
    }
    if (caseItem.related_rule_status !== undefined) badges.appendChild(statusBadge(caseItem.related_rule_status));
    if (caseItem.blocker_kind !== undefined && caseItem.blocker_kind !== null) {
      badges.appendChild(statusBadge(caseItem.blocker_kind));
    }
    head.appendChild(badges);
    card.appendChild(head);

    const entries = [];
    if (caseItem.governing_clause !== undefined) entries.push(["بند حاکم", rawCode(caseItem.governing_clause)]);
    if (caseItem.related_rule_id !== undefined) entries.push(["شناسه قاعده مرتبط", rawCode(caseItem.related_rule_id)]);
    if (caseItem.datum_status !== undefined) entries.push(["وضعیت مبنای اندازه‌گیری", caseItem.datum_status === null ? MISSING : rawCode(caseItem.datum_status)]);
    if (caseItem.blocker_kind !== undefined) entries.push(["نوع مسدودکننده", caseItem.blocker_kind === null ? MISSING : rawCode(caseItem.blocker_kind)]);
    if (caseItem.blocker_detail !== undefined) entries.push(["جزئیات مسدودکننده", caseItem.blocker_detail === null ? MISSING : String(caseItem.blocker_detail)]);
    if (caseItem.required_quantity !== undefined) entries.push(["کمیت لازم", valueNode(caseItem.required_quantity)]);
    if (caseItem.available_quantity !== undefined) entries.push(["کمیت در دسترس", valueNode(caseItem.available_quantity)]);
    if (caseItem.missing_definition !== undefined) entries.push(["تعریف مفقود", caseItem.missing_definition === null ? MISSING : String(caseItem.missing_definition)]);
    if (caseItem.required_input !== undefined) entries.push(["ورودی لازم", caseItem.required_input === null ? MISSING : String(caseItem.required_input)]);
    if (caseItem.required_decision !== undefined) entries.push(["تصمیم لازم", caseItem.required_decision === null ? MISSING : String(caseItem.required_decision)]);
    if (entries.length > 0) card.appendChild(renderKV(entries));
    card.appendChild(detailsBlock("داده کامل این مورد مهار", [valueNode(caseItem)], false));
    return card;
  }

  function renderAnchorageAndDevelopmentSection(report) {
    const children = [];
    const evidence = report.anchorage_evidence && typeof report.anchorage_evidence === "object"
      ? report.anchorage_evidence
      : null;

    const anchorageEntries = [
      ["تأیید مهار در این اجرا (anchorage_verified)", booleanBadge(report.anchorage_verified, "تأییدشده", "تأییدنشده")],
    ];
    if (evidence) {
      anchorageEntries.push(["شواهد مهار مسدود است (is_blocked)", evidence.is_blocked !== undefined
        ? booleanBadge(evidence.is_blocked)
        : MISSING]);
      anchorageEntries.push(["تعداد موارد مسدود در شواهد", evidence.blocked_case_count !== undefined
        ? (evidence.blocked_case_count === null ? MISSING : String(evidence.blocked_case_count))
        : MISSING]);
    }
    children.push(subsection("خلاصه مهار", [renderKV(anchorageEntries)]));

    if (evidence) {
      if (evidence.run_outcome !== undefined) {
        const outcomeWrap = h("div");
        if (evidence.run_outcome && typeof evidence.run_outcome === "object" && evidence.run_outcome.note) {
          outcomeWrap.appendChild(h("p", {
            class: "check-message",
            text: String(evidence.run_outcome.note),
          }));
        }
        outcomeWrap.appendChild(renderKV([
          ["نتیجه اجرای مهار", valueNode(evidence.run_outcome)],
        ]));
        children.push(subsection("نتیجه اجرای مهار", [outcomeWrap]));
      }

      const cases = Array.isArray(evidence.cases) ? evidence.cases : [];
      children.push(subsection("موارد شواهد مهار", [
        cases.length > 0
          ? cases.map(renderAnchorageCase)
          : emptyInline("موردی در anchorage_evidence.cases ثبت نشده است."),
      ]));

      if (evidence.mostofinejad_evidence !== undefined) {
        children.push(subsection("شواهد Mostofinejad", [
          detailsBlock("داده کامل mostofinejad_evidence", [valueNode(evidence.mostofinejad_evidence)], false),
        ]));
      }
      children.push(detailsBlock("داده کامل anchorage_evidence", [valueNode(evidence)], false));
    } else {
      children.push(emptyInline("بخش anchorage_evidence در گزارش موجود نیست."));
    }

    children.push(subsection("گام‌های طول توسعه", [
      renderStepsTable(report.development_length_steps, "گام طول توسعه‌ای در گزارش ثبت نشده است."),
    ]));

    const flex = report.flexural_extension;
    if (flex && typeof flex === "object") {
      const flexEntries = [];
      if (flex.is_requested !== undefined) flexEntries.push(["درخواست شده است", booleanBadge(flex.is_requested)]);
      if (flex.step !== undefined) {
        flexEntries.push([
          "گام امتداد خمشی",
          flex.step === null
            ? h("span", { class: "muted", text: "در این اجرا گامی ثبت نشده است (null)." })
            : renderStepCard(flex.step, "امتداد خمشی"),
        ]);
      }
      children.push(subsection("امتداد خمشی", [
        renderKV(flexEntries),
        detailsBlock("داده کامل flexural_extension", [valueNode(flex)], false),
      ]));
    } else {
      children.push(subsection("امتداد خمشی", [
        emptyInline(flex === null ? "flexural_extension برابر null است." : "بخش flexural_extension در گزارش موجود نیست."),
      ]));
    }

    return reportSection(
      "مهار، طول توسعه و امتداد خمشی",
      "شواهد مسدود مهار با نتیجه تأیید مهار در همین اجرا متفاوت است؛ هر دو جداگانه نمایش داده می‌شوند.",
      children
    );
  }

  Object.assign(KEY_LABELS, {
    date: "تاریخ",
    field_name: "نام فیلد",
    required_verification: "تأیید لازم",
    required_quantity: "کمیت لازم",
    available_quantity: "کمیت در دسترس",
    start_point: "نقطه شروع",
    end_point: "نقطه پایان",
    blocker_kind: "نوع مسدودکننده",
    blocker_detail: "جزئیات مسدودکننده",
    missing_definition: "تعریف مفقود",
    required_input: "ورودی لازم",
    required_decision: "تصمیم لازم",
    derivable_geometry: "هندسه قابل استخراج",
    requires_user_design_input: "نیازمند ورودی طراحی کاربر",
    geometry_units: "واحدهای هندسه",
    is_verifiable: "قابل بررسی",
    governing_clause: "بند حاکم",
    related_rule_id: "شناسه قاعده مرتبط",
    related_rule_status: "وضعیت قاعده مرتبط",
    datum_status: "وضعیت مبنای اندازه‌گیری",
    evidence_paths: "مسیرهای شواهد",
    case: "مورد",
    selected: "انتخاب‌شده",
    ranking_rule: "قاعده رتبه‌بندی",
    evaluations: "ارزیابی‌ها",
    verified_case: "مورد تأییدشده",
    is_zeros: "صفر است",
  });

  function renderWarningsAndLimitationsSection(report) {
    const children = [];

    const warnings = report.warnings;
    const warningContent = Array.isArray(warnings)
      ? warnings.length > 0
        ? renderMessageList(warnings, "")
        : emptyInline("هشدار ثبت‌شده‌ای در گزارش وجود ندارد.")
      : warnings === undefined || warnings === null
        ? emptyInline("بخش warnings در گزارش موجود نیست.")
        : valueNode(warnings);
    children.push(subsection("هشدارها", [warningContent]));

    const diagnostics = report.diagnostics;
    const diagnosticContent = Array.isArray(diagnostics)
      ? diagnostics.length > 0
        ? diagnostics.map(renderDiagnosticItem)
        : emptyInline("تشخیصی در گزارش ثبت نشده است.")
      : diagnostics === undefined || diagnostics === null
        ? emptyInline("بخش diagnostics در گزارش موجود نیست.")
        : valueNode(diagnostics);
    children.push(subsection("تشخیص‌ها", [diagnosticContent]));

    const limitations = report.limitations;
    let limitationContent;
    if (Array.isArray(limitations)) {
      if (limitations.length === 0) {
        limitationContent = emptyInline("محدودیتی در گزارش ثبت نشده است.");
      } else {
        const list = h("ul", { class: "limitations-list" });
        for (const item of limitations) {
          const li = h("li");
          appendAny(li, item);
          list.appendChild(li);
        }
        limitationContent = list;
      }
    } else if (limitations === undefined || limitations === null) {
      limitationContent = emptyInline("بخش limitations در گزارش موجود نیست.");
    } else {
      limitationContent = valueNode(limitations);
    }
    children.push(subsection("محدودیت‌ها", [limitationContent]));

    return reportSection(
      "هشدارها، تشخیص‌ها و محدودیت‌ها",
      "این بخش‌ها بخشی از قرارداد گزارش سرور هستند و حذف یا بازتفسیر نمی‌شوند.",
      children
    );
  }

  function renderInputsAndMetadataSection(report, textReport) {
    const children = [];

    children.push(subsection("فراداده گزارش", [
      renderKV([
        ["نسخه طرح‌واره گزارش (schema_version)", report.schema_version !== undefined ? rawCode(report.schema_version) : MISSING],
        ["نوع گزارش (report_kind)", report.report_kind !== undefined ? rawCode(report.report_kind) : MISSING],
        ["حالت (mode)", report.mode !== undefined ? rawCode(report.mode) : MISSING],
        ["وضعیت کلی (overall_status)", statusBadge(report.overall_status)],
        ["قابل نهایی‌سازی (is_finalizable)", booleanBadge(report.is_finalizable, "بله", "خیر")],
        ["تأیید مهار (anchorage_verified)", booleanBadge(report.anchorage_verified, "تأییدشده", "تأییدنشده")],
        ["حکم کنترل (check_verdict)", report.check_verdict === undefined || report.check_verdict === null
          ? h("span", { class: "muted", text: MISSING })
          : statusBadge(report.check_verdict)],
        ["دلیل حکم کنترل", report.check_verdict_reason === undefined || report.check_verdict_reason === null
          ? MISSING
          : String(report.check_verdict_reason)],
        ["مساحت آرماتور لازم (as_design)", report.as_design === undefined || report.as_design === null
          ? MISSING
          : valueNode(report.as_design)],
      ]),
    ]));

    children.push(subsection("ورودی‌های بازتولیدشده در گزارش", [
      report.inputs !== undefined && report.inputs !== null
        ? detailsBlock("داده کامل inputs (شامل هندسه، مصالح، بارها، پوشش، مهار و منشأ ورودی‌ها)", [valueNode(report.inputs)], false)
        : emptyInline("بخش inputs در گزارش موجود نیست."),
    ]));

    if (typeof textReport === "string") {
      const pre = h("pre", { class: "text-report", dir: "ltr" });
      pre.textContent = textReport;
      children.push(subsection("گزارش متنی تولیدشده توسط سرور", [
        detailsBlock("مشاهده گزارش متنی خام", [pre], false),
      ]));
    }

    const knownKeys = new Set([
      "schema_version",
      "report_kind",
      "mode",
      "inputs",
      "overall_status",
      "is_finalizable",
      "anchorage_verified",
      "check_verdict",
      "check_verdict_reason",
      "as_design",
      "candidates",
      "compliant_candidate_count",
      "recommended_candidate",
      "recommendation_status",
      "selection_rationale",
      "finalization",
      "anchorage_evidence",
      "per_candidate_checks",
      "checks_summary",
      "shear",
      "development_length_steps",
      "flexural_extension",
      "diagnostics",
      "limitations",
      "warnings",
    ]);
    const extraEntries = Object.entries(report).filter(([key]) => !knownKeys.has(key));
    if (extraEntries.length > 0) {
      const extraBox = h("div");
      extraBox.appendChild(renderKV(extraEntries.map(([key, value]) => [labelForKey(key), valueNode(value)])));
      children.push(subsection("فیلدهای اضافی گزارش", [
        detailsBlock("داده کامل فیلدهای اضافی", [extraBox], false),
      ]));
    }

    return reportSection(
      "فراداده، ورودی‌های گزارش و نسخه متنی",
      "برای دانلود گزارش کامل از دکمه‌های بالای صفحه استفاده کنید.",
      children
    );
  }

  function renderReport(report, textReport) {
    clearNode(resultBody);
    reportMetaText.textContent = [
      `نسخه طرح‌واره: ${report.schema_version === undefined || report.schema_version === null ? MISSING : report.schema_version}`,
      `نوع گزارش: ${report.report_kind === undefined || report.report_kind === null ? MISSING : report.report_kind}`,
      `حالت: ${report.mode === undefined || report.mode === null ? MISSING : report.mode}`,
    ].join(" • ");

    resultBody.appendChild(renderHero(report));
    resultBody.appendChild(renderFinalizationSection(report));
    resultBody.appendChild(renderRecommendationSection(report));
    resultBody.appendChild(renderCandidatesAndChecksSection(report));
    resultBody.appendChild(renderShearSection(report));
    resultBody.appendChild(renderAnchorageAndDevelopmentSection(report));
    resultBody.appendChild(renderWarningsAndLimitationsSection(report));
    resultBody.appendChild(renderInputsAndMetadataSection(report, textReport));
  }

  function returnToInputs() {
    const invalid = document.querySelector("[aria-invalid='true']");
    const target = invalid || getControl("bw_mm") || formError || form;
    focusElement(target);
  }

  function init() {
    if (!form) return;
    setLoading(false);
    showResultsEmpty();

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (state.isLoading) return;
      submitDesign();
    });

    if (errorBackBtn) {
      errorBackBtn.addEventListener("click", returnToInputs);
    }
    if (editInputsBtn) {
      editInputsBtn.addEventListener("click", returnToInputs);
    }
    if (downloadJsonBtn) {
      downloadJsonBtn.addEventListener("click", downloadJsonReport);
    }
    if (downloadTextBtn) {
      downloadTextBtn.addEventListener("click", downloadTextReport);
    }
    if (printBtn) {
      printBtn.addEventListener("click", printReport);
    }
    if (loadSampleBtn) {
      loadSampleBtn.title = "بارگذاری ورودی‌های مثال مستند README (خروجی مرجع PASS)";
      loadSampleBtn.addEventListener("click", fillSample);
    }

    updateServiceStatus();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
