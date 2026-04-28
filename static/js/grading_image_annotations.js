/**
 * P2: 答题图批注（归一化坐标）+ 关联量规条目；教师可编辑，学生只读展示。
 */
(function () {
    function readJsonScript(id, fallback) {
        var el = document.getElementById(id);
        if (!el || !el.textContent) return fallback;
        try {
            return JSON.parse(el.textContent);
        } catch (e) {
            return fallback;
        }
    }

    function rubricLabel(map, rid) {
        if (!map || !rid) return "";
        return map[String(rid)] || String(rid);
    }

    function matchWrap(wrap, ann) {
        var page = parseInt(wrap.getAttribute("data-page"), 10);
        var key = wrap.getAttribute("data-image-key") || "legacy";
        return ann.page === page && String(ann.imageKey) === String(key);
    }

    function renderPins(wrap, items, map, readOnly) {
        var layer = wrap.querySelector(".annotation-pins-layer");
        if (!layer) return;
        layer.innerHTML = "";
        var here = items.filter(function (a) {
            return matchWrap(wrap, a);
        });
        here.forEach(function (ann, i) {
            var pin = document.createElement("button");
            pin.type = "button";
            pin.className = "annotation-pin";
            pin.style.left = ann.nx * 100 + "%";
            pin.style.top = ann.ny * 100 + "%";
            var label = rubricLabel(map, ann.rubricId);
            var fullTip =
                (label ? "量规：" + label + "。" : "") +
                ((ann.note || "").trim() || "无备注") +
                (readOnly ? "" : "。双击删除");
            pin.removeAttribute("title");
            pin.setAttribute(
                "aria-label",
                fullTip.length > 220 ? fullTip.slice(0, 217) + "…" : fullTip
            );
            pin.textContent = String((i % 9) + 1);
            if (!readOnly) {
                pin.addEventListener("dblclick", function (ev) {
                    ev.preventDefault();
                    ev.stopPropagation();
                    var idx = items.indexOf(ann);
                    if (idx >= 0) items.splice(idx, 1);
                    document
                        .querySelectorAll(".grade-annotate-wrap")
                        .forEach(function (w) {
                            renderPins(w, items, map, false);
                        });
                    var hidden = document.getElementById("id_image_annotations_json");
                    if (hidden) hidden.value = JSON.stringify(items);
                });
            }
            layer.appendChild(pin);
        });
    }

    function bindEdit() {
        var hidden = document.getElementById("id_image_annotations_json");
        var initialEl = document.getElementById("annotation-initial-data");
        var map = readJsonScript("annotation-rubric-map-data", {});
        if (!hidden) return;

        var items = readJsonScript("annotation-initial-data", []);
        hidden.value = JSON.stringify(items);

        var modeBtn = document.getElementById("annotation-mode-toggle");
        var wraps = document.querySelectorAll(".grade-annotate-wrap");

        function setMode(on) {
            wraps.forEach(function (w) {
                if (on) w.classList.add("annotation-mode-on");
                else w.classList.remove("annotation-mode-on");
            });
            if (modeBtn) {
                modeBtn.setAttribute("aria-pressed", on ? "true" : "false");
                modeBtn.textContent = on ? "退出批注" : "图上批注";
            }
        }

        function redraw() {
            wraps.forEach(function (w) {
                renderPins(w, items, map, false);
            });
            hidden.value = JSON.stringify(items);
        }

        wraps.forEach(function (wrap) {
            var hit = wrap.querySelector(".annotation-hit-layer");
            var img = wrap.querySelector("img");
            if (!hit || !img) return;
            hit.addEventListener("click", function (ev) {
                if (!wrap.classList.contains("annotation-mode-on")) return;
                ev.preventDefault();
                ev.stopPropagation();
                var sel = document.getElementById("annotation-rubric-select");
                var rubricId = sel && sel.value ? sel.value : "";
                var rubricOptions =
                    sel && sel.options
                        ? Array.prototype.filter.call(sel.options, function (o) {
                              return o.value;
                          })
                        : [];
                if (rubricOptions.length && !rubricId) {
                    alert("请先在「关联量规条目」中选择一项，再点击答卷图打点。");
                    return;
                }
                var rect = img.getBoundingClientRect();
                if (!rect.width || !rect.height) return;
                var nx = (ev.clientX - rect.left) / rect.width;
                var ny = (ev.clientY - rect.top) / rect.height;
                nx = Math.max(0, Math.min(1, nx));
                ny = Math.max(0, Math.min(1, ny));
                var page = parseInt(wrap.getAttribute("data-page"), 10);
                var imageKey = wrap.getAttribute("data-image-key") || "legacy";
                items.push({
                    page: page,
                    imageKey: String(imageKey),
                    nx: Math.round(nx * 10000) / 10000,
                    ny: Math.round(ny * 10000) / 10000,
                    rubricId: rubricId,
                    note: "",
                });
                redraw();
            });
        });

        if (modeBtn) {
            modeBtn.addEventListener("click", function () {
                var cur = document.querySelector(
                    ".grade-annotate-wrap.annotation-mode-on"
                );
                setMode(!cur);
            });
        }

        redraw();
    }

    function bindView() {
        var root = document.getElementById("student-answer-annotate-root");
        if (!root) return;
        var items = readJsonScript("annotation-initial-data", []);
        var map = readJsonScript("annotation-rubric-map-data", {});
        document.querySelectorAll(".grade-annotate-wrap").forEach(function (w) {
            renderPins(w, items, map, true);
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", function () {
            bindEdit();
            bindView();
        });
    } else {
        bindEdit();
        bindView();
    }
})();
