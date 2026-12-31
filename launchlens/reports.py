"""Plain-language PDF reports generated only from redacted scan records."""

from collections import Counter
from datetime import datetime
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, LongTable, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, TableStyle

REPORT_FORMAT_VERSION = "2"
AREA_NAMES = {"security": "Security", "reliability": "Reliability", "configuration": "Configuration", "efficiency": "Resource limits"}
DECISION_TEXT = {
    "NO-GO": "Fix important settings before deployment",
    "INCOMPLETE": "More information is needed before scoring",
    "REVIEW": "Review the issues before deployment",
    "GO WITH CHECKS": "No blocking issue found by these checks",
}
PLAIN_TITLES = {
    "SEC001": "Container uses the administrator (root) account",
    "SEC002": "Check which account runs the container",
    "SEC003": "Container has extra privileges",
    "SEC004": "Container can access sensitive host resources",
    "SEC005": "Container shares the host computer's network",
    "SEC006": "Possible password or key written in files",
    "SEC007": "Workflow has broad write access",
    "SEC008": "Pull-request workflow needs a trust review",
    "REL001": "Add or review the application health check",
    "REL002": "Set a restart policy for a long-running service",
    "EFF001": "Set CPU and memory limits",
    "CFG001": "Container image can change between deployments",
    "CFG002": "Workflow action can change between runs",
    "APP001": "Check whether debug mode is enabled",
}
PLAIN_EXPLANATIONS = {
    "SEC001": "The container settings explicitly select root, the administrator-level account inside the container.",
    "SEC002": "This file does not clearly select a non-root account. The base image may already set one, so check its defaults.",
    "SEC003": "The service has privileged: true, which gives it extra access to the host computer.",
    "SEC004": "The service mounts Docker's control socket or the host computer's root folder.",
    "SEC005": "The service is set to share the host computer's network instead of using an isolated container network.",
    "SEC006": "A value looks like a password, API key or private key. Its value is hidden. Demonstration placeholders may also trigger this check.",
    "SEC007": "This workflow or job sets permissions: write-all instead of choosing specific permissions.",
    "SEC008": "An elevated pull-request workflow is combined with a pattern that may use untrusted pull-request content. Review it before deployment.",
    "REL001": "No active health check is declared here, or it is turned off. A health check asks whether a service is responding correctly. The base image may already supply one.",
    "REL002": "No active restart policy was found. For a service expected to stay running, decide what should happen after it exits.",
    "EFF001": "The service does not declare both CPU and memory limits in the supported settings. This does not tell us how much it actually uses.",
    "CFG001": "The image uses a changeable reference rather than a fixed image digest. Even a version tag can later point to different image contents.",
    "CFG002": "An external workflow action uses a tag or branch rather than an exact commit. Its contents could change between runs.",
    "APP001": "A source-text pattern appears to enable debug mode. It may be unused code or a comment; verify the settings used in production.",
}


def register_fonts():
    regular = Path("C:/Windows/Fonts/arial.ttf")
    bold = Path("C:/Windows/Fonts/arialbd.ttf")
    if regular.is_file() and bold.is_file():
        if "LaunchLens" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("LaunchLens", str(regular)))
            pdfmetrics.registerFont(TTFont("LaunchLens-Bold", str(bold)))
        pdfmetrics.registerFontFamily("LaunchLens", normal="LaunchLens", bold="LaunchLens-Bold")
        return "LaunchLens", "LaunchLens-Bold"
    return "Helvetica", "Helvetica-Bold"


def title(finding):
    return PLAIN_TITLES.get(finding["rule_id"], finding["title"])


def generate_pdf(result, *, compress=True):
    regular, bold = register_fonts()
    navy, teal = colors.HexColor("#14233B"), colors.HexColor("#0F766E")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="LLBody", fontName=regular, fontSize=9.5, leading=13.5, spaceAfter=6, textColor=navy, splitLongWords=True))
    styles.add(ParagraphStyle(name="LLTitle", fontName=bold, fontSize=26, leading=31, spaceAfter=8, textColor=navy))
    styles.add(ParagraphStyle(name="LLHeading", fontName=bold, fontSize=13, leading=17, spaceBefore=12, spaceAfter=7, textColor=teal, keepWithNext=True))
    styles.add(ParagraphStyle(name="LLSmall", parent=styles["LLBody"], fontSize=8, leading=11, spaceAfter=5))
    styles.add(ParagraphStyle(name="LLCode", parent=styles["LLBody"], fontName="Courier", fontSize=8, leading=11, backColor=colors.HexColor("#F1F5F9"), borderPadding=6))
    face = pdfmetrics.getFont(regular).face
    glyphs = getattr(face, "charToGlyph", None)

    def text(value):
        value = str(value)
        if glyphs is not None:
            value = "".join(c if ord(c) in glyphs or c == "\n" else "?" for c in value)
        else:
            value = value.encode("cp1252", errors="replace").decode("cp1252")
        return escape(value).replace("\n", "<br/>")

    def p(value, style="LLBody"):
        return Paragraph(text(value), styles[style])

    def field(label, value):
        return Paragraph("<b>" + text(label) + "</b> " + text(value), styles["LLBody"])

    story = []
    def heading(value):
        story.append(p(value, "LLHeading"))

    def table(rows, widths):
        grid = LongTable([[p(cell, "LLSmall") for cell in row] for row in rows], colWidths=widths, repeatRows=1, hAlign="LEFT")
        grid.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDEFEA")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LINEBELOW", (0, 0), (-1, 0), .5, teal),
        ]))
        story.extend([grid, Spacer(1, 8)])

    readiness = result["readiness"]
    score = f"{readiness['overall']} / 100" if readiness["overall"] is not None else "Not scored"
    try:
        scan_time = datetime.fromisoformat(result["created_at"]).strftime("%d %b %Y, %H:%M UTC")
    except ValueError:
        scan_time = result["created_at"]
    story += [p("LaunchLens", "LLTitle"), p("Deployment readiness report", "LLHeading"),
              p(result["label"]), p("Scanned: " + scan_time, "LLSmall")]
    heading("1. Your result at a glance")
    story += [p(DECISION_TEXT[readiness["decision"]], "LLHeading"), p("Decision: " + readiness["decision"], "LLSmall")]
    if readiness["decision"] == "NO-GO":
        story.append(p(f"{len(readiness['blockers'])} confirmed high-priority security settings need attention. They block readiness even if the score is high."))
    elif readiness["decision"] == "INCOMPLETE":
        story.append(p("Some configuration could not be fully checked, or no supported deployment configuration was provided. No overall score is given. Review the file notes and any issues already found."))
    elif readiness["decision"] == "REVIEW":
        story.append(p("A high-priority issue needs review, or the overall score is below 80. Check the findings and confirm whether the potential risks apply to your application."))
    else:
        story.append(p("The supported checks found no blocking issue. Complete your normal testing and manual review before deploying."))
    table([["Readiness score", "Issues found", "Files accepted", "Files skipped"],
           [score, len(result["findings"]), result["coverage"]["accepted"], result["coverage"]["skipped"]]], [140, 110, 125, 124])
    counts = Counter(f["severity"] for f in result["findings"])
    story.append(p("Priority counts: " + ", ".join(f"{key} {counts[key]}" for key in ("critical", "high", "medium", "low", "info")), "LLSmall"))
    heading("Start with these fixes")
    for number, finding in enumerate(result["findings"][:3], 1):
        story.append(field(f"{number}. {title(finding)}", finding["path"]))
    if not result["findings"]:
        story.append(p("No issue was found by the applicable checks. Review what was checked at the end of this report."))
    heading("How to read this report")
    story += [field("Confirmed setting:", "The setting was found in a file. This does not prove it can be exploited."),
              field("Potential risk:", "The pattern needs checking. The application or base image may already handle it."),
              p("LaunchLens reads files; it does not run your application. A high score is not a guarantee of security or successful deployment.")]

    story.append(PageBreak())
    heading("2. Issues and how to fix them")
    story.append(p("Work through higher-priority issues first. The examples suggest changes; LaunchLens has not edited any of your files."))
    if not result["findings"]:
        story.append(p("No findings from the applicable checks."))
    for number, finding in enumerate(result["findings"], 1):
        certainty = "Confirmed setting" if finding["certainty"] == "confirmed configuration" else "Potential risk - check the context"
        location = finding["path"] + (f" | line {finding['line']}" if finding["line"] else "")
        block = [p(f"{number}. {title(finding)}", "LLHeading"),
                 p(f"{finding['severity'].title()} priority | {AREA_NAMES[finding['category']]} | {certainty}", "LLSmall"),
                 field("Where:", location + " | " + finding["subject"].replace("final runtime", "final container settings")),
                 field("What we found:", PLAIN_EXPLANATIONS.get(finding["rule_id"], finding["explanation"])),
                 field("Why it matters:", finding["impact"]), field("What to change:", finding["remediation"]),
                 Preformatted(finding["snippet"], styles["LLCode"], maxLineLength=92),
                 p("Example only: adapt it to your application and test the change.", "LLSmall")]
        reference = finding.get("reference", "")
        if reference.startswith("https://"):
            block.append(Paragraph('<link href=' + quoteattr(reference) + ' color="#0F766E">Read the technical reference</link> | ' + text(finding["rule_id"]) + " v" + text(finding["rule_version"]), styles["LLSmall"]))
        story.append(KeepTogether(block))

    story.append(Spacer(1, 14))
    heading("3. Why you received this score")
    story.append(p("Each checked area starts at 100. Issues subtract points from that area. The overall score combines the areas using the shares below."))
    table([["Area", "Score out of 100", "Share of overall score"]] + [
        [AREA_NAMES[key], "Not checked" if value is None else f"{value:g}", f"{readiness['weights'][key]:.0%}"]
        for key, value in readiness["categories"].items()], [190, 130, 179])
    story.append(p("Resource limits checks whether CPU and memory bounds are declared. It does not measure actual resource use."))
    story.append(p("An area that was not checked is left out and the remaining shares are rescaled. Category scores can show partial results, but the overall score stays hidden when supported deployment checks are incomplete."))
    story.append(field("Points per confirmed issue:", "Critical: 30; high: 20; medium: 10; low: 3; info: 0."))
    story.append(p("Potential risks remove half as many points because they need more context. For example, a high-priority potential risk removes 10 points from its area instead of 20."))
    story.append(p("A 20-point security deduction is not 20 points off the overall score: security contributes only its share. Each area stops at zero. The final score is rounded to a whole number, with .5 rounded up."))
    heading("Points removed in this scan")
    story.append(Spacer(1, 1))
    if readiness["deductions"]:
        by_id = {f["id"]: (number, f) for number, f in enumerate(result["findings"], 1)}
        rows = [["Issue", "Area", "Points removed\nfrom this area"]]
        for deduction in sorted(readiness["deductions"], key=lambda item: by_id[item["id"]][0]):
            number, finding = by_id[deduction["id"]]
            rows.append([f"{number}. {title(finding)}\n{finding['path']}", AREA_NAMES[deduction["category"]], f"{deduction['points']:g}"])
        table(rows, [300, 99, 100])
    else:
        story.append(p("No points were removed by the applicable checks."))

    heading("4. What was checked")
    story.append(p(f"{len(result['checks'])} rule checks were evaluated across {result['coverage']['deployment_files']} deployment files. {result['coverage']['incomplete']} files were only partly read or could not be read."))
    states = {"parsed": "Configuration read", "unanalysed": "Limited text checks only", "partial": "Partly checked", "incomplete": "Could not read"}
    table([["File", "Type", "Check status"]] + [[f["path"], f["kind"], states.get(f["status"], f["status"])] for f in result["files"]], [280, 99, 120])
    if result["warnings"]:
        heading("File notes to review")
        for warning in result["warnings"]:
            story.append(p(warning, "LLSmall"))
    names = list(dict.fromkeys(t["name"] for t in result["technologies"]))
    if names:
        story.append(field("Technology clues:", ", ".join(names)))
        story.append(p("These names come from filenames, imports and configuration. They do not prove how the application runs.", "LLSmall"))
    heading("What this report cannot tell you")
    story.append(p("The application was not run. LaunchLens does not check every known software vulnerability, every possible password pattern or every configuration rule. Skipped files were not assessed. Settings inherited from images or other files may need manual review. Suggested changes are not applied automatically."))
    story.append(p("Configuration read means the supported structure could be read, not that every deployment setting is valid. Limited text checks means only the supported credential/debug patterns were used; it is not a full review of that programming language."))
    story.append(p("Passwords and keys detected by the patterns are hidden in this report. Missing font characters are shown as ?.", "LLSmall"))
    story.append(p(f"Technical details: scan {result['id']} | engine {result['engine_version']} | score policy {readiness['policy_version']} | report format {REPORT_FORMAT_VERSION}", "LLSmall"))
    if result.get("revision"):
        story.append(p("GitHub commit checked: " + result["revision"], "LLSmall"))

    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, leftMargin=48, rightMargin=48, topMargin=45, bottomMargin=44, title="LaunchLens Deployment Readiness Report", author="LaunchLens", pageCompression=int(compress))
    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(teal)
        canvas.line(48, 34, A4[0] - 48, 34)
        canvas.setFont(regular, 8)
        canvas.setFillColor(navy)
        canvas.drawString(48, 22, "LaunchLens | Files checked without running application code")
        canvas.drawRightString(A4[0] - 48, 22, f"Page {doc.page}")
        canvas.restoreState()
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
