/* Stillprice Real Bill Receipt PNG generator (100% client-side HTML5 Canvas, zero external dependencies). */
(function () {
  "use strict";

  function track(name, props) {
    try {
      if (typeof window.stillpriceTrack === "function") window.stillpriceTrack(name, props || {});
    } catch (e) {}
  }

  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function wrapLines(ctx, text, maxWidth, maxLines) {
    var words = String(text || "").split(/\s+/);
    var lines = [];
    var line = "";
    for (var i = 0; i < words.length; i++) {
      var test = line ? line + " " + words[i] : words[i];
      if (ctx.measureText(test).width > maxWidth && line) {
        lines.push(line);
        line = words[i];
        if (maxLines && lines.length >= maxLines - 1) {
          var rest = words.slice(i).join(" ");
          while (rest.length > 3 && ctx.measureText(rest + "...").width > maxWidth) {
            rest = rest.slice(0, -1);
          }
          lines.push(rest === words.slice(i).join(" ") ? rest : rest + "...");
          return lines;
        }
      } else {
        line = test;
      }
    }
    if (line) lines.push(line);
    return lines;
  }

  function drawReceipt(spec) {
    var W = 1200, H = 630;
    var canvas = document.createElement("canvas");
    canvas.width = W;
    canvas.height = H;
    var ctx = canvas.getContext("2d");

    // Background: deep Stillprice ink
    ctx.fillStyle = "#0A0A0A";
    ctx.fillRect(0, 0, W, H);

    // Subtle outer editorial frame
    ctx.strokeStyle = "#262522";
    ctx.lineWidth = 2;
    roundRect(ctx, 24, 24, W - 48, H - 48, 12);
    ctx.stroke();

    // Subtle top accent rule
    ctx.fillStyle = "#D4A359";
    ctx.fillRect(56, 52, 56, 3);

    // Eyebrow & title
    ctx.fillStyle = "#A39E93";
    ctx.font = '600 13px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
    ctx.fillText("( REAL BILL RECEIPT )", 56, 82);

    ctx.fillStyle = "#F6F2EA";
    ctx.font = '600 32px Georgia, "Times New Roman", serif';
    ctx.fillText(spec.title || "Monthly Shopify App Bill", 56, 122);

    // Store tier / inputs pill line
    ctx.fillStyle = "#C9C3B8";
    ctx.font = '400 17px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
    ctx.fillText(spec.inputsLine || "", 56, 152);

    // Divider
    ctx.strokeStyle = "#242320";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(56, 174);
    ctx.lineTo(W - 56, 174);
    ctx.stroke();

    // Left panel: Spotlight App (Headline vs Real Bill)
    var lx = 56, ly = 196, lw = 610, lh = 318;
    ctx.fillStyle = "#141412";
    roundRect(ctx, lx, ly, lw, lh, 10);
    ctx.fill();
    ctx.strokeStyle = "#2B2925";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    ctx.fillStyle = "#A39E93";
    ctx.font = '600 12px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
    ctx.fillText((spec.primaryLabel || "SPOTLIGHT APP").toUpperCase(), lx + 28, ly + 36);

    ctx.fillStyle = "#F6F2EA";
    ctx.font = '600 28px Georgia, "Times New Roman", serif';
    ctx.fillText(spec.primaryApp || "", lx + 28, ly + 72);

    // Row 1: Headline / Base plan
    ctx.fillStyle = "#B8B2A6";
    ctx.font = '400 16px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
    ctx.fillText(spec.baseLabel || "List / base plan", lx + 28, ly + 118);
    ctx.fillStyle = "#F6F2EA";
    ctx.font = '600 20px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
    var baseVal = spec.baseAmount || "";
    ctx.fillText(baseVal, lx + lw - 28 - ctx.measureText(baseVal).width, ly + 118);

    // Row 2: Overage / extra usage line (highlighted)
    ctx.fillStyle = "#E89B6C";
    ctx.font = '600 16px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
    ctx.fillText(spec.overageLabel || "Usage / overage line", lx + 28, ly + 158);
    ctx.font = '700 20px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
    var ovVal = spec.overageAmount || "";
    ctx.fillText(ovVal, lx + lw - 28 - ctx.measureText(ovVal).width, ly + 158);

    // Dashed receipt divider
    ctx.save();
    ctx.strokeStyle = "#3A3731";
    ctx.setLineDash([6, 6]);
    ctx.beginPath();
    ctx.moveTo(lx + 28, ly + 186);
    ctx.lineTo(lx + lw - 28, ly + 186);
    ctx.stroke();
    ctx.restore();

    // Real Monthly Bill total
    ctx.fillStyle = "#A39E93";
    ctx.font = '600 13px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
    ctx.fillText("REAL MONTHLY BILL", lx + 28, ly + 220);

    ctx.fillStyle = "#F6F2EA";
    ctx.font = '600 54px Georgia, "Times New Roman", serif';
    ctx.fillText(spec.realTotal || "", lx + 28, ly + 278);

    if (spec.primaryNote) {
      ctx.fillStyle = "#9B968B";
      ctx.font = '400 13px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
      var noteLines = wrapLines(ctx, spec.primaryNote, lw - 56, 1);
      ctx.fillText(noteLines[0] || "", lx + 28, ly + 302);
    }

    // Right panel: Side-by-Side Comparison
    var rx = lx + lw + 24, ry = ly, rw = W - 56 - rx, rh = lh;
    ctx.fillStyle = "#111613";
    roundRect(ctx, rx, ry, rw, rh, 10);
    ctx.fill();
    ctx.strokeStyle = "#253A2E";
    ctx.lineWidth = 1.5;
    ctx.stroke();

    ctx.fillStyle = "#79C99E";
    ctx.font = '600 12px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
    ctx.fillText((spec.compareLabel || "SIDE-BY-SIDE COMPARISON").toUpperCase(), rx + 26, ry + 36);

    ctx.fillStyle = "#F6F2EA";
    ctx.font = '600 26px Georgia, "Times New Roman", serif';
    var cmpAppLines = wrapLines(ctx, spec.compareApp || "", rw - 52, 2);
    ctx.fillText(cmpAppLines[0] || "", rx + 26, ry + 72);

    ctx.fillStyle = "#79C99E";
    ctx.font = '600 44px Georgia, "Times New Roman", serif';
    ctx.fillText(spec.compareTotal || "", rx + 26, ry + 130);

    if (spec.comparePlan) {
      ctx.fillStyle = "#B8B2A6";
      ctx.font = '400 15px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
      var planLines = wrapLines(ctx, spec.comparePlan, rw - 52, 2);
      for (var p = 0; p < planLines.length; p++) {
        ctx.fillText(planLines[p], rx + 26, ry + 162 + p * 20);
      }
    }

    if (spec.savingsBadge) {
      ctx.fillStyle = "#1B3326";
      roundRect(ctx, rx + 26, ry + 206, rw - 52, 42, 6);
      ctx.fill();
      ctx.strokeStyle = "#2E5B43";
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = "#8EE0B3";
      ctx.font = '600 15px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
      ctx.fillText(spec.savingsBadge, rx + 40, ry + 232);
    }

    if (spec.secondaryLine) {
      ctx.fillStyle = "#9B968B";
      ctx.font = '400 13.5px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
      var secLines = wrapLines(ctx, spec.secondaryLine, rw - 52, 2);
      for (var s = 0; s < secLines.length; s++) {
        ctx.fillText(secLines[s], rx + 26, ry + 276 + s * 18);
      }
    }

    // Bottom footer bar
    ctx.strokeStyle = "#242320";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(56, 536);
    ctx.lineTo(W - 56, 536);
    ctx.stroke();

    ctx.fillStyle = "#9B968B";
    ctx.font = '400 14px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
    ctx.fillText(spec.verifiedLine || "Verified vendor prices · USD · monthly billing", 56, 572);

    // Stillprice wordmark + URL stamp on bottom right
    var stampUrl = spec.urlStamp || "stillprice.com";
    ctx.fillStyle = "#A39E93";
    ctx.font = '400 14px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
    var uw = ctx.measureText(stampUrl).width;
    ctx.fillText(stampUrl, W - 56 - uw, 586);

    ctx.fillStyle = "#F6F2EA";
    ctx.font = '600 20px Georgia, "Times New Roman", serif';
    var brand = "STILLPRICE";
    var bw = ctx.measureText(brand).width;
    ctx.fillText(brand, W - 56 - bw, 564);

    return canvas;
  }

  function download(spec) {
    var canvas = drawReceipt(spec);
    var filename = (spec.filename || "stillprice-real-bill-receipt") + ".png";
    track("receipt_download", {
      calculator: spec.calculator || "calculator",
      app: spec.trackApp || spec.primaryApp || "unknown"
    });
    if (canvas.toBlob) {
      canvas.toBlob(function (blob) {
        if (!blob) return;
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(function () { URL.revokeObjectURL(url); }, 1500);
      }, "image/png");
    } else {
      var a = document.createElement("a");
      a.href = canvas.toDataURL("image/png");
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    }
  }

  function copyText(spec, statusEl) {
    var text = spec.shareText || "";
    track("receipt_copy", {
      calculator: spec.calculator || "calculator",
      app: spec.trackApp || spec.primaryApp || "unknown"
    });
    function done(ok) {
      if (!statusEl) return;
      statusEl.textContent = ok ? "Copied share text." : "Could not copy.";
      setTimeout(function () { statusEl.textContent = ""; }, 2600);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(false); });
    } else {
      try {
        var ta = document.createElement("textarea");
        ta.value = text;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        document.body.removeChild(ta);
        done(true);
      } catch (e) {
        done(false);
      }
    }
  }

  window.StillpriceReceipt = {
    drawReceipt: drawReceipt,
    download: download,
    copyText: copyText
  };
})();
