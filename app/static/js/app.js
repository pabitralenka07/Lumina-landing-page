/* Progressive enhancement for gallery, smooth scroll, forms, and demo checkout */
"use strict";

(() => {
  const NAME_MIN_LEN = 1;
  const NAME_MAX_LEN = 80;
  const EMAIL_MAX_LEN = 254;
  const MESSAGE_MIN_LEN = 10;
  const MESSAGE_MAX_LEN = 2000;
  const ADDRESS_MIN_LEN = 3;
  const ADDRESS_MAX_LEN = 120;
  const CITY_MIN_LEN = 2;
  const CITY_MAX_LEN = 80;
  const POSTAL_MIN_LEN = 3;
  const POSTAL_MAX_LEN = 20;
  const COUNTRY_MIN_LEN = 2;
  const COUNTRY_MAX_LEN = 80;

  const hasControlChars = (value, allowNewlines = false) => {
    for (let i = 0; i < value.length; i += 1) {
      const code = value.charCodeAt(i);
      const ch = value[i];
      if (allowNewlines && (ch === "\n" || ch === "\r" || ch === "\t")) {
        continue;
      }
      if (code < 32 || code === 127 || (code >= 0x80 && code <= 0x9f)) {
        return true;
      }
    }
    return false;
  };

  const validateName = (raw) => {
    if (typeof raw !== "string") return "Name must be text.";
    if (hasControlChars(raw)) return "Name cannot contain control characters or line breaks.";
    const cleaned = raw.trim();
    if (cleaned.length < NAME_MIN_LEN || cleaned.length > NAME_MAX_LEN) {
      return `Name must be between ${NAME_MIN_LEN} and ${NAME_MAX_LEN} characters.`;
    }
    return "";
  };

  const validateEmail = (raw) => {
    if (typeof raw !== "string") return "Email must be text.";
    if (hasControlChars(raw)) return "Email cannot contain control characters or line breaks.";
    const cleaned = raw.trim().toLowerCase();
    if (!cleaned) return "Enter a valid email address (for example, name@example.com).";
    if (cleaned.length > EMAIL_MAX_LEN) {
      return `Email must be ${EMAIL_MAX_LEN} characters or fewer.`;
    }
    if (/\s/.test(cleaned)) {
      return "Enter a valid email address (for example, name@example.com).";
    }
    const parts = cleaned.split("@");
    if (parts.length !== 2 || !parts[0] || !parts[1]) {
      return "Enter a valid email address (for example, name@example.com).";
    }
    const domain = parts[1];
    if (
      !domain.includes(".") ||
      domain.startsWith(".") ||
      domain.endsWith(".") ||
      domain.includes("..")
    ) {
      return "Enter a valid email address (for example, name@example.com).";
    }
    return "";
  };

  const validateMessage = (raw) => {
    if (typeof raw !== "string") return "Message must be text.";
    if (hasControlChars(raw, true)) return "Message contains unsupported control characters.";
    const cleaned = raw.trim();
    if (cleaned.length < MESSAGE_MIN_LEN || cleaned.length > MESSAGE_MAX_LEN) {
      return `Message must be between ${MESSAGE_MIN_LEN} and ${MESSAGE_MAX_LEN} characters.`;
    }
    return "";
  };

  const validateTextField = (raw, minLen, maxLen, label) => {
    if (typeof raw !== "string") return `${label} must be text.`;
    if (hasControlChars(raw)) return `${label} cannot contain control characters or line breaks.`;
    const cleaned = raw.trim();
    if (cleaned.length < minLen || cleaned.length > maxLen) {
      return `${label} must be between ${minLen} and ${maxLen} characters.`;
    }
    return "";
  };

  const formatCents = (cents, currency) => {
    const dollars = Math.floor(cents / 100);
    const rem = cents % 100;
    const formatted = `${dollars.toLocaleString("en-US")}.${String(rem).padStart(2, "0")}`;
    return currency === "USD" ? `$${formatted}` : `${currency} ${formatted}`;
  };

  const isStaticDemo = () => document.body && document.body.dataset.staticDemo === "true";

  const calculateTaxCents = (subtotalCents, taxRate) => {
    // Round half-up using fixed-point integer math to stay consistent with server Decimal math.
    const scaled = Math.round(subtotalCents * taxRate * 1e6);
    return Math.floor((scaled + 500000) / 1e6);
  };

  const generateDemoOrderRef = () => {
    if (window.crypto && typeof window.crypto.getRandomValues === "function") {
      const bytes = new Uint8Array(4);
      window.crypto.getRandomValues(bytes);
      const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0"))
        .join("")
        .toUpperCase();
      return `LUM-${hex}`;
    }
    return `LUM-${Math.floor(Math.random() * 0xffffffff)
      .toString(16)
      .padStart(8, "0")
      .toUpperCase()}`;
  };

  const submitStaticDemo = (url, payload) => {
    if (url === "/api/contact") {
      return {
        status: 200,
        ok: true,
        data: {
          ok: true,
          message: "Message recorded in browser demo mode. No real email was sent.",
        },
      };
    }

    if (url === "/api/subscribe") {
      return {
        status: 200,
        ok: true,
        data: {
          ok: true,
          message: "You are subscribed in browser demo mode.",
        },
      };
    }

    if (url === "/api/order") {
      const purchaseSection = document.getElementById("purchase");
      const unitPriceCents = Number((purchaseSection && purchaseSection.dataset.unitPriceCents) || "0");
      const shippingFlatCents = Number((purchaseSection && purchaseSection.dataset.shippingFlatCents) || "0");
      const freeThresholdCents = Number((purchaseSection && purchaseSection.dataset.freeThresholdCents) || "0");
      const taxRate = Number((purchaseSection && purchaseSection.dataset.taxRate) || "0");
      const currency = (purchaseSection && purchaseSection.dataset.currency) || "USD";
      const quantity = Number(payload.quantity || 1);

      const subtotalCents = quantity * unitPriceCents;
      const shippingCents = subtotalCents >= freeThresholdCents ? 0 : shippingFlatCents;
      const taxCents = calculateTaxCents(subtotalCents, taxRate);
      const totalCents = subtotalCents + shippingCents + taxCents;

      return {
        status: 201,
        ok: true,
        data: {
          ok: true,
          order: {
            order_ref: generateDemoOrderRef(),
            status: "demo (static)",
            quantity,
            currency,
            unit_price_cents: unitPriceCents,
            subtotal_cents: subtotalCents,
            shipping_cents: shippingCents,
            tax_cents: taxCents,
            total_cents: totalCents,
            formatted: {
              unit_price: formatCents(unitPriceCents, currency),
              subtotal: formatCents(subtotalCents, currency),
              shipping: formatCents(shippingCents, currency),
              tax: formatCents(taxCents, currency),
              total: formatCents(totalCents, currency),
            },
            notice:
              "Demo order recorded in browser demo mode. No payment card was collected and no charge was made.",
          },
        },
      };
    }

    return {
      status: 404,
      ok: false,
      data: { ok: false, error: "Demo endpoint not available in static mode." },
    };
  };

  const setFieldError = (input, errorEl, message) => {
    if (!input || !errorEl) return;
    errorEl.textContent = message;
    if (message) {
      input.setAttribute("aria-invalid", "true");
    } else {
      input.removeAttribute("aria-invalid");
    }
  };

  const showBanner = (el, message) => {
    if (!el) return;
    if (message) {
      el.textContent = message;
      el.hidden = false;
    } else {
      el.textContent = "";
      el.hidden = true;
    }
  };

  const postJson = async (url, payload) => {
    if (isStaticDemo()) {
      return submitStaticDemo(url, payload);
    }

    const response = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(payload),
    });
    let data = {};
    try {
      data = await response.json();
    } catch {
      data = {};
    }
    return { status: response.status, ok: response.ok, data };
  };

  /* 1. Smooth anchor scrolling only when reduced motion is not requested */
  const initSmoothScrolling = () => {
    const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    document.addEventListener("click", (event) => {
      const link = event.target.closest('a[href^="#"]');
      if (!link) return;
      const targetId = link.getAttribute("href");
      if (!targetId || targetId === "#") return;
      const targetEl = document.querySelector(targetId);
      if (!targetEl) return;
      if (!prefersReducedMotion.matches) {
        event.preventDefault();
        targetEl.scrollIntoView({ behavior: "smooth", block: "start" });
        if (history.replaceState) {
          history.replaceState(null, "", targetId);
        }
      }
    });
  };

  /* 2. Accessible product image gallery */
  const initGallery = () => {
    const mainImg = document.getElementById("gallery-main-img");
    const captionEl = document.getElementById("gallery-caption");
    const thumbsContainer = document.querySelector(".gallery-thumbs");
    if (!mainImg || !captionEl || !thumbsContainer) return;

    const buttons = Array.from(thumbsContainer.querySelectorAll(".gallery-thumb"));
    const activateButton = (btn) => {
      const { src, alt, caption } = btn.dataset;
      if (src) mainImg.setAttribute("src", src);
      if (alt) mainImg.setAttribute("alt", alt);
      if (caption) captionEl.textContent = caption;
      buttons.forEach((other) => {
        other.setAttribute("aria-pressed", other === btn ? "true" : "false");
      });
    };

    thumbsContainer.addEventListener("click", (event) => {
      const btn = event.target.closest(".gallery-thumb");
      if (btn) activateButton(btn);
    });

    thumbsContainer.addEventListener("keydown", (event) => {
      const current = event.target.closest(".gallery-thumb");
      if (!current) return;
      const idx = buttons.indexOf(current);
      if (idx === -1) return;

      let nextIdx = -1;
      if (event.key === "ArrowRight" || event.key === "ArrowDown") {
        nextIdx = (idx + 1) % buttons.length;
      } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
        nextIdx = (idx - 1 + buttons.length) % buttons.length;
      }
      if (nextIdx !== -1) {
        event.preventDefault();
        buttons[nextIdx].focus();
        activateButton(buttons[nextIdx]);
      }
    });
  };

  /* 3. Purchase quantity estimate & native <dialog> mock checkout */
  const initCheckout = () => {
    const purchaseSection = document.getElementById("purchase");
    const qtyInput = document.getElementById("purchase-qty");
    const qtyErrorEl = document.getElementById("purchase-qty-error");
    const subtotalEl = document.getElementById("estimate-subtotal");
    const shippingEl = document.getElementById("estimate-shipping");
    const taxEl = document.getElementById("estimate-tax");
    const totalEl = document.getElementById("estimate-total");
    const openBtn = document.getElementById("open-checkout-btn");

    const dialog = document.getElementById("checkout-dialog");
    const closeBtn = document.getElementById("close-checkout-btn");
    const cancelBtn = document.getElementById("cancel-checkout-btn");
    const doneBtn = document.getElementById("done-checkout-btn");
    const formView = document.getElementById("checkout-form-view");
    const confirmView = document.getElementById("checkout-confirmation-view");
    const qtyDisplay = document.getElementById("checkout-qty-display");

    const orderForm = document.getElementById("order-form");
    const orderAlert = document.getElementById("order-alert");
    const orderSubmit = document.getElementById("order-submit");

    if (!purchaseSection || !qtyInput || !openBtn || !dialog || !orderForm) return;

    const unitPriceCents = Number(purchaseSection.dataset.unitPriceCents || "0");
    const shippingFlatCents = Number(purchaseSection.dataset.shippingFlatCents || "0");
    const freeThresholdCents = Number(purchaseSection.dataset.freeThresholdCents || "0");
    const taxRate = Number(purchaseSection.dataset.taxRate || "0");
    const currency = purchaseSection.dataset.currency || "USD";
    const maxQty = Number(purchaseSection.dataset.maxQuantity || "10");

    let lastTriggerEl = null;

    const getValidatedQty = () => {
      const raw = qtyInput.value.trim();
      if (!/^\d+$/.test(raw)) {
        return { qty: null, error: `Quantity must be a whole number from 1 to ${maxQty}.` };
      }
      const parsed = Number(raw);
      if (!Number.isInteger(parsed) || parsed < 1 || parsed > maxQty) {
        return { qty: null, error: `Quantity must be a whole number from 1 to ${maxQty}.` };
      }
      return { qty: parsed, error: "" };
    };

    const updateEstimate = () => {
      const { qty, error } = getValidatedQty();
      setFieldError(qtyInput, qtyErrorEl, error);
      if (qty === null) {
        subtotalEl.textContent = "—";
        shippingEl.textContent = "—";
        taxEl.textContent = "—";
        totalEl.textContent = "—";
        return false;
      }

      const estSubtotal = qty * unitPriceCents;
      const estShipping = estSubtotal >= freeThresholdCents ? 0 : shippingFlatCents;
      const estTax = calculateTaxCents(estSubtotal, taxRate);
      const estTotal = estSubtotal + estShipping + estTax;

      subtotalEl.textContent = formatCents(estSubtotal, currency);
      shippingEl.textContent =
        estShipping === 0 ? "Free" : formatCents(estShipping, currency);
      taxEl.textContent = formatCents(estTax, currency);
      totalEl.textContent = formatCents(estTotal, currency);
      return true;
    };

    updateEstimate();
    qtyInput.addEventListener("input", updateEstimate);

    const fieldDefs = [
      {
        key: "name",
        input: document.getElementById("order-name"),
        errorEl: document.getElementById("order-name-error"),
        validate: validateName,
      },
      {
        key: "email",
        input: document.getElementById("order-email"),
        errorEl: document.getElementById("order-email-error"),
        validate: validateEmail,
      },
      {
        key: "address_line1",
        input: document.getElementById("order-address"),
        errorEl: document.getElementById("order-address-error"),
        validate: (v) =>
          validateTextField(v, ADDRESS_MIN_LEN, ADDRESS_MAX_LEN, "Street address"),
      },
      {
        key: "city",
        input: document.getElementById("order-city"),
        errorEl: document.getElementById("order-city-error"),
        validate: (v) => validateTextField(v, CITY_MIN_LEN, CITY_MAX_LEN, "City"),
      },
      {
        key: "postal_code",
        input: document.getElementById("order-postal"),
        errorEl: document.getElementById("order-postal-error"),
        validate: (v) => validateTextField(v, POSTAL_MIN_LEN, POSTAL_MAX_LEN, "Postal code"),
      },
      {
        key: "country",
        input: document.getElementById("order-country"),
        errorEl: document.getElementById("order-country-error"),
        validate: (v) => validateTextField(v, COUNTRY_MIN_LEN, COUNTRY_MAX_LEN, "Country"),
      },
    ];

    const resetDialogState = () => {
      formView.hidden = false;
      confirmView.hidden = true;
      showBanner(orderAlert, "");
      fieldDefs.forEach(({ input, errorEl }) => setFieldError(input, errorEl, ""));
    };

    const closeDialog = () => {
      if (dialog.open) {
        dialog.close();
      }
      if (lastTriggerEl && typeof lastTriggerEl.focus === "function") {
        lastTriggerEl.focus();
      }
    };

    dialog.addEventListener("close", () => {
      if (lastTriggerEl && typeof lastTriggerEl.focus === "function") {
        lastTriggerEl.focus();
      }
    });

    openBtn.addEventListener("click", () => {
      const { qty, error } = getValidatedQty();
      if (qty === null) {
        setFieldError(qtyInput, qtyErrorEl, error);
        qtyInput.focus();
        return;
      }
      lastTriggerEl = openBtn;
      resetDialogState();
      qtyDisplay.textContent = String(qty);
      dialog.showModal();
      const firstField = fieldDefs[0].input;
      if (firstField) firstField.focus();
    });

    if (closeBtn) closeBtn.addEventListener("click", closeDialog);
    if (cancelBtn) cancelBtn.addEventListener("click", closeDialog);
    if (doneBtn) doneBtn.addEventListener("click", closeDialog);

    orderForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      showBanner(orderAlert, "");

      const { qty, error: qtyErr } = getValidatedQty();
      if (qty === null) {
        showBanner(orderAlert, qtyErr);
        return;
      }

      let hasErrors = false;
      const payload = { quantity: qty };
      fieldDefs.forEach(({ key, input, errorEl, validate }) => {
        const err = validate(input.value);
        setFieldError(input, errorEl, err);
        if (err) hasErrors = true;
        payload[key] = input.value;
      });

      if (hasErrors) {
        showBanner(orderAlert, "Please fix the highlighted fields before placing your demo order.");
        const firstInvalid = fieldDefs.find((f) => f.input.getAttribute("aria-invalid") === "true");
        if (firstInvalid) firstInvalid.input.focus();
        return;
      }

      orderSubmit.disabled = true;
      orderSubmit.textContent = "Processing...";
      try {
        const result = await postJson("/api/order", payload);
        if (result.ok && result.data.ok && result.data.order) {
          const order = result.data.order;
          const fmt = order.formatted || {};

          document.getElementById("confirmation-notice").textContent = order.notice || "";
          document.getElementById("confirm-order-ref").textContent = order.order_ref || "";
          document.getElementById("confirm-status").textContent = order.status || "";
          document.getElementById("confirm-qty").textContent = String(order.quantity || "");
          document.getElementById("confirm-subtotal").textContent = fmt.subtotal || "";
          document.getElementById("confirm-shipping").textContent =
            order.shipping_cents === 0 ? "Free" : fmt.shipping || "";
          document.getElementById("confirm-tax").textContent = fmt.tax || "";
          document.getElementById("confirm-total").textContent = fmt.total || "";

          formView.hidden = true;
          confirmView.hidden = false;
          orderForm.reset();
          if (doneBtn) doneBtn.focus();
        } else if (result.data && result.data.errors) {
          fieldDefs.forEach(({ key, input, errorEl }) => {
            setFieldError(input, errorEl, result.data.errors[key] || "");
          });
          showBanner(
            orderAlert,
            result.data.errors.quantity || "Please correct the highlighted order fields."
          );
        } else {
          showBanner(orderAlert, result.data.error || "Unable to complete demo order right now.");
        }
      } catch {
        showBanner(orderAlert, "Network error while placing demo order. Please check your connection.");
      } finally {
        orderSubmit.disabled = false;
        orderSubmit.textContent = "Place demo order";
      }
    });
  };

  /* 4. Product updates signup form */
  const initSignupForm = () => {
    const form = document.getElementById("signup-form");
    const emailInput = document.getElementById("signup-email");
    const emailError = document.getElementById("signup-email-error");
    const consentInput = document.getElementById("signup-consent");
    const consentError = document.getElementById("signup-consent-error");
    const alertEl = document.getElementById("signup-alert");
    const statusEl = document.getElementById("signup-status");
    const submitBtn = document.getElementById("signup-submit");

    if (!form || !emailInput || !consentInput || !submitBtn) return;

    const defaultLabel = submitBtn.textContent.trim();

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      showBanner(alertEl, "");
      showBanner(statusEl, "");

      const emailErr = validateEmail(emailInput.value);
      const consentErr = consentInput.checked
        ? ""
        : "Please confirm that you want to receive updates.";

      setFieldError(emailInput, emailError, emailErr);
      setFieldError(consentInput, consentError, consentErr);

      if (emailErr || consentErr) {
        showBanner(alertEl, "Please fix the errors below to sign up.");
        (emailErr ? emailInput : consentInput).focus();
        return;
      }

      submitBtn.disabled = true;
      submitBtn.textContent = "Submitting...";
      try {
        const result = await postJson("/api/subscribe", {
          email: emailInput.value,
          consent: consentInput.checked,
        });
        if (result.ok && result.data.ok) {
          showBanner(statusEl, result.data.message || "Subscribed to demo updates.");
          form.reset();
        } else if (result.data && result.data.errors) {
          setFieldError(emailInput, emailError, result.data.errors.email || "");
          setFieldError(consentInput, consentError, result.data.errors.consent || "");
          showBanner(alertEl, "Please fix the errors below to sign up.");
        } else {
          showBanner(alertEl, result.data.error || "Unable to save subscription right now.");
        }
      } catch {
        showBanner(alertEl, "Network error while subscribing. Please try again.");
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = defaultLabel;
      }
    });
  };

  /* 5. Contact form */
  const initContactForm = () => {
    const form = document.getElementById("contact-form");
    const nameInput = document.getElementById("contact-name");
    const nameError = document.getElementById("contact-name-error");
    const emailInput = document.getElementById("contact-email");
    const emailError = document.getElementById("contact-email-error");
    const messageInput = document.getElementById("contact-message");
    const messageError = document.getElementById("contact-message-error");
    const websiteInput = document.getElementById("contact-website");
    const alertEl = document.getElementById("contact-alert");
    const statusEl = document.getElementById("contact-status");
    const submitBtn = document.getElementById("contact-submit");

    if (!form || !nameInput || !emailInput || !messageInput || !submitBtn) return;

    const defaultLabel = submitBtn.textContent.trim();

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      showBanner(alertEl, "");
      showBanner(statusEl, "");

      const nameErr = validateName(nameInput.value);
      const emailErr = validateEmail(emailInput.value);
      const messageErr = validateMessage(messageInput.value);

      setFieldError(nameInput, nameError, nameErr);
      setFieldError(emailInput, emailError, emailErr);
      setFieldError(messageInput, messageError, messageErr);

      if (nameErr || emailErr || messageErr) {
        showBanner(alertEl, "Please correct the highlighted fields before sending.");
        const firstBad = [
          [nameErr, nameInput],
          [emailErr, emailInput],
          [messageErr, messageInput],
        ].find(([err]) => Boolean(err));
        if (firstBad) firstBad[1].focus();
        return;
      }

      submitBtn.disabled = true;
      submitBtn.textContent = "Sending...";
      try {
        const result = await postJson("/api/contact", {
          name: nameInput.value,
          email: emailInput.value,
          message: messageInput.value,
          website: websiteInput ? websiteInput.value : "",
        });

        if (result.ok && result.data.ok) {
          showBanner(statusEl, result.data.message || "Message recorded for this demo.");
          form.reset();
        } else if (result.data && result.data.errors) {
          setFieldError(nameInput, nameError, result.data.errors.name || "");
          setFieldError(emailInput, emailError, result.data.errors.email || "");
          setFieldError(messageInput, messageError, result.data.errors.message || "");
          showBanner(alertEl, "Please correct the highlighted fields before sending.");
        } else {
          showBanner(alertEl, result.data.error || "Unable to send your message right now.");
        }
      } catch {
        showBanner(alertEl, "Network error while sending message. Please try again.");
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = defaultLabel;
      }
    });
  };

  /* 6. Optional active-section highlighting with IntersectionObserver */
  const initNavHighlight = () => {
    if (!("IntersectionObserver" in window)) return;
    const navLinks = Array.from(document.querySelectorAll('.nav-link[href^="#"]'));
    const sections = navLinks
      .map((link) => document.querySelector(link.getAttribute("href")))
      .filter(Boolean);

    if (sections.length === 0) return;

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          const id = `#${entry.target.id}`;
          navLinks.forEach((link) => {
            link.classList.toggle("is-active", link.getAttribute("href") === id);
          });
        });
      },
      { rootMargin: "-35% 0px -55% 0px" }
    );

    sections.forEach((section) => observer.observe(section));
  };

  initSmoothScrolling();
  initGallery();
  initCheckout();
  initSignupForm();
  initContactForm();
  initNavHighlight();
})();
