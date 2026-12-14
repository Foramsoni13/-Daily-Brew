(function () {
  const CHAT_STORAGE_KEY = "daily_brew_chat_history_v1";
  const CART_STORAGE_KEY = "daily_brew_cart_v1";
  const AUTH_TOKEN_KEY = "daily_brew_auth_token_v1";
  const REQUEST_TIMEOUT_MS = 40000;
  const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;
  const SLUG_PATTERN = /^[a-z0-9-]+$/i;
  const VALID_VIEWS = [
    "dashboard",
    "products",
    "offers",
    "chat",
    "about",
    "auth",
    "checkout",
    "confirmation",
    "orders",
  ];
  const WELCOME_TEXT =
    "Your coffee companion, always ready to help. Ask me about cold brew recipes, storage, caffeine, active offers, or checking on your order (in English or Hinglish).";

  function init() {
    // Shared navigation
    const mainNav = document.getElementById("mainNav");
    const navToggleBtn = document.getElementById("navToggleBtn");
    const brandHomeLink = document.getElementById("brandHomeLink");
    const headerChatBtn = document.getElementById("headerChatBtn");
    const headerAuthBtn = document.getElementById("headerAuthBtn");
    const headerOrdersBtn = document.getElementById("headerOrdersBtn");
    const headerLogoutBtn = document.getElementById("headerLogoutBtn");

    // Offer banner & offers view
    const offerBanner = document.getElementById("offerBanner");
    const offerBannerTitle = document.getElementById("offerBannerTitle");
    const offerBannerCode = document.getElementById("offerBannerCode");
    const offerBannerNote = document.getElementById("offerBannerNote");
    const copyBannerCodeBtn = document.getElementById("copyBannerCodeBtn");

    // Dashboard elements
    const dashboardProductsGrid = document.getElementById("dashboardProductsGrid");
    const dashboardReviewsGrid = document.getElementById("dashboardReviewsGrid");
    const dashboardOfferStatus = document.getElementById("dashboardOfferStatus");
    const dashboardOfferCodeRow = document.getElementById("dashboardOfferCodeRow");
    const dashboardOfferCode = document.getElementById("dashboardOfferCode");
    const dashboardCopyOfferBtn = document.getElementById("dashboardCopyOfferBtn");
    const heroShopBtn = document.getElementById("heroShopBtn");
    const heroChatBtn = document.getElementById("heroChatBtn");
    const dashboardSeeAllBtn = document.getElementById("dashboardSeeAllBtn");
    const dashboardViewOffersBtn = document.getElementById("dashboardViewOffersBtn");
    const dashboardAboutBtn = document.getElementById("dashboardAboutBtn");
    const dashboardOpenChatBtn = document.getElementById("dashboardOpenChatBtn");

    // Offers view elements
    const offerPageStatusBadge = document.getElementById("offerPageStatusBadge");
    const offerPageTitle = document.getElementById("offerPageTitle");
    const offerPageNote = document.getElementById("offerPageNote");
    const offerPageDates = document.getElementById("offerPageDates");
    const offerPageCodeWrap = document.getElementById("offerPageCodeWrap");
    const offerPageCode = document.getElementById("offerPageCode");
    const offerPageCopyBtn = document.getElementById("offerPageCopyBtn");
    const offerShopBtn = document.getElementById("offerShopBtn");

    // Shop listing + Product detail elements
    const shopListingSection = document.getElementById("shopListingSection");
    const shopProductCount = document.getElementById("shopProductCount");
    const shopProductsGrid = document.getElementById("shopProductsGrid");
    const productDetailWrap = document.getElementById("productDetailWrap");
    const backToShopBtn = document.getElementById("backToShopBtn");
    const productSwitcher = document.getElementById("productSwitcher");
    const productErrorState = document.getElementById("productErrorState");
    const productErrorTitle = document.getElementById("productErrorTitle");
    const productErrorMessage = document.getElementById("productErrorMessage");
    const productContent = document.getElementById("productContent");
    const productMainImage = document.getElementById("productMainImage");
    const productGallery = document.getElementById("productGallery");
    const packInfo = document.getElementById("packInfo");
    const productBadge = document.getElementById("productBadge");
    const productName = document.getElementById("productName");
    const productSubtitle = document.getElementById("productSubtitle");
    const productPrice = document.getElementById("productPrice");
    const productMrp = document.getElementById("productMrp");
    const productDiscount = document.getElementById("productDiscount");
    const productDescription = document.getElementById("productDescription");
    const nutritionNote = document.getElementById("nutritionNote");
    const benefitsList = document.getElementById("benefitsList");
    const ingredientsList = document.getElementById("ingredientsList");
    const serveList = document.getElementById("serveList");
    const faqList = document.getElementById("faqList");
    const reviewsList = document.getElementById("reviewsList");
    const reviewComposeBox = document.getElementById("reviewComposeBox");
    const reviewAuthHint = document.getElementById("reviewAuthHint");
    const reviewFeedback = document.getElementById("reviewFeedback");
    const reviewForm = document.getElementById("reviewForm");
    const reviewRating = document.getElementById("reviewRating");
    const reviewComment = document.getElementById("reviewComment");
    const reviewSubmitBtn = document.getElementById("reviewSubmitBtn");
    const qtyDec = document.getElementById("qtyDec");
    const qtyInc = document.getElementById("qtyInc");
    const qtyValue = document.getElementById("qtyValue");
    const addToCartBtn = document.getElementById("addToCartBtn");
    const cartFeedback = document.getElementById("cartFeedback");

    // Cart elements
    const cartToggleBtn = document.getElementById("cartToggleBtn");
    const closeCartBtn = document.getElementById("closeCartBtn");
    const cartDrawer = document.getElementById("cartDrawer");
    const cartAccountNote = document.getElementById("cartAccountNote");
    const cartCount = document.getElementById("cartCount");
    const cartItems = document.getElementById("cartItems");
    const cartFooter = document.getElementById("cartFooter");
    const cartSubtotal = document.getElementById("cartSubtotal");
    const checkoutBtn = document.getElementById("checkoutBtn");
    const clearCartBtn = document.getElementById("clearCartBtn");

    // Auth elements
    const authHeading = document.getElementById("authHeading");
    const authContextNote = document.getElementById("authContextNote");
    const authFeedback = document.getElementById("authFeedback");
    const loginForm = document.getElementById("loginForm");
    const loginEmail = document.getElementById("loginEmail");
    const loginPassword = document.getElementById("loginPassword");
    const toggleLoginPwd = document.getElementById("toggleLoginPwd");
    const loginSubmitBtn = document.getElementById("loginSubmitBtn");
    const authBackBtn = document.getElementById("authBackBtn");
    const switchToRegisterLink = document.getElementById("switchToRegisterLink");
    const registerForm = document.getElementById("registerForm");
    const registerName = document.getElementById("registerName");
    const registerEmail = document.getElementById("registerEmail");
    const registerPassword = document.getElementById("registerPassword");
    const toggleRegisterPwd = document.getElementById("toggleRegisterPwd");
    const registerSubmitBtn = document.getElementById("registerSubmitBtn");
    const switchToLoginLink = document.getElementById("switchToLoginLink");

    // Checkout elements
    const checkoutBackToShopBtn = document.getElementById("checkoutBackToShopBtn");
    const checkoutForm = document.getElementById("checkoutForm");
    const checkoutUserBanner = document.getElementById("checkoutUserBanner");
    const checkoutError = document.getElementById("checkoutError");
    const checkoutName = document.getElementById("checkoutName");
    const checkoutPhone = document.getElementById("checkoutPhone");
    const checkoutPincode = document.getElementById("checkoutPincode");
    const checkoutAddress = document.getElementById("checkoutAddress");
    const checkoutCity = document.getElementById("checkoutCity");
    const checkoutCoupon = document.getElementById("checkoutCoupon");
    const placeOrderBtn = document.getElementById("placeOrderBtn");
    const checkoutSummaryItems = document.getElementById("checkoutSummaryItems");
    const checkoutSubtotal = document.getElementById("checkoutSubtotal");
    const checkoutDiscountRow = document.getElementById("checkoutDiscountRow");
    const checkoutDiscount = document.getElementById("checkoutDiscount");
    const checkoutTotal = document.getElementById("checkoutTotal");

    // Order confirmation elements
    const confirmationRef = document.getElementById("confirmationRef");
    const confirmationEmail = document.getElementById("confirmationEmail");
    const confirmationAddress = document.getElementById("confirmationAddress");
    const confirmationItems = document.getElementById("confirmationItems");
    const confirmationSubtotal = document.getElementById("confirmationSubtotal");
    const confirmationDiscountRow = document.getElementById("confirmationDiscountRow");
    const confirmationDiscount = document.getElementById("confirmationDiscount");
    const confirmationTotal = document.getElementById("confirmationTotal");
    const confirmationOrdersBtn = document.getElementById("confirmationOrdersBtn");
    const confirmationShopBtn = document.getElementById("confirmationShopBtn");
    const confirmationChatBtn = document.getElementById("confirmationChatBtn");

    // Order history elements
    const ordersBackToShopBtn = document.getElementById("ordersBackToShopBtn");
    const ordersList = document.getElementById("ordersList");

    // About CTA
    const aboutChatBtn = document.getElementById("aboutChatBtn");

    // Brew Buddy chat elements
    const chatMessages = document.getElementById("chatMessages");
    const chatForm = document.getElementById("chatForm");
    const messageInput = document.getElementById("messageInput");
    const sendBtn = document.getElementById("sendBtn");
    const clearChatBtn = document.getElementById("clearChatBtn");
    const errorBanner = document.getElementById("errorBanner");
    const quickPrompts = document.getElementById("quickPrompts");
    const sidebar = document.getElementById("sidebar");
    const openSidebarBtn = document.getElementById("openSidebarBtn");
    const closeSidebarBtn = document.getElementById("closeSidebarBtn");

    let catalogProducts = [];
    let selectedSlug = "classic-cold-brew";
    let currentQty = 1;
    let isSending = false;
    let typingNode = null;
    let history = loadHistory();
    let currentUser = null;
    let pendingPostAuthView = null;
    let activeOffer = null;

    // ------------------------------------------------------------------ helpers
    function storefrontAssetUrl(relPath) {
      if (!relPath) return "assets/classic-cold-brew.jpg";
      if (relPath.startsWith("/storefront/")) return relPath.slice("/storefront/".length);
      if (relPath.startsWith("/")) return relPath.replace(/^\/+/, "");
      return relPath.replace(/^\/+/, "");
    }

    function getTodayInIndia() {
      const host = window.location.hostname;
      const isLocal = host === "localhost" || host === "127.0.0.1";
      if (isLocal) {
        const override = new URLSearchParams(window.location.search).get("today");
        if (override && DATE_PATTERN.test(override.trim())) {
          return override.trim();
        }
      }
      return new Intl.DateTimeFormat("en-CA", {
        timeZone: "Asia/Kolkata",
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
      }).format(new Date());
    }

    async function copyCodeWithFeedback(btn, code) {
      const original = btn.textContent;
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(code);
        }
        btn.textContent = "Copied " + code;
      } catch (_) {
        btn.textContent = "Code: " + code;
      }
      window.setTimeout(() => {
        btn.textContent = original;
      }, 2000);
    }

    // ------------------------------------------------------------------ navigation
    function showView(viewName, options) {
      const opts = options || {};
      const target = VALID_VIEWS.includes(viewName) ? viewName : "dashboard";
      for (const name of VALID_VIEWS) {
        const sec = document.getElementById("view-" + name);
        if (sec) sec.hidden = name !== target;
      }
      const navButtons = mainNav.querySelectorAll(".nav-btn");
      for (const btn of navButtons) {
        btn.classList.toggle("active", btn.dataset.nav === target);
      }
      mainNav.classList.remove("open");
      navToggleBtn.setAttribute("aria-expanded", "false");

      if (target === "products") {
        if (opts.showListing) {
          shopListingSection.hidden = false;
          productDetailWrap.hidden = true;
        } else if (opts.showDetail) {
          shopListingSection.hidden = true;
          productDetailWrap.hidden = false;
        }
      }

      if (target === "checkout") {
        if (!currentUser) {
          pendingPostAuthView = "checkout";
          showAuthFeedback("Please sign in or create an account to continue to checkout.", false);
          showView("auth");
          return;
        }
        renderCheckoutSummary();
      }

      if (target === "orders") {
        if (!currentUser) {
          pendingPostAuthView = "orders";
          showAuthFeedback("Please sign in to view your order history.", false);
          showView("auth");
          return;
        }
        loadOrderHistory();
      }

      if (window.location.hash !== "#" + target) {
        window.history.replaceState(null, "", "#" + target + window.location.search);
      }
      window.scrollTo({ top: 0, behavior: "smooth" });
      if (target === "chat") {
        scrollToBottom();
      }
    }

    // ------------------------------------------------------------------ auth & checkout
    function getAuthToken() {
      try {
        return localStorage.getItem(AUTH_TOKEN_KEY) || "";
      } catch (_) {
        return "";
      }
    }

    function setAuthToken(token) {
      try {
        if (token) {
          localStorage.setItem(AUTH_TOKEN_KEY, token);
        } else {
          localStorage.removeItem(AUTH_TOKEN_KEY);
        }
      } catch (_) {
        // Ignore storage errors.
      }
    }

    function updateAuthUI() {
      if (currentUser) {
        headerAuthBtn.textContent = currentUser.name;
        headerOrdersBtn.hidden = false;
        headerLogoutBtn.hidden = false;
        cartAccountNote.textContent = "Signed in as " + currentUser.name + " (" + currentUser.email + ").";
        checkoutUserBanner.textContent = "Ordering as " + currentUser.name + " (" + currentUser.email + ")";
        reviewAuthHint.textContent = "Signed in as " + currentUser.name + ".";
        reviewForm.hidden = false;
        if (!checkoutName.value.trim()) {
          checkoutName.value = currentUser.name;
        }
      } else {
        headerAuthBtn.textContent = "Sign In";
        headerOrdersBtn.hidden = true;
        headerLogoutBtn.hidden = true;
        cartAccountNote.textContent = "Sign in or create an account when you proceed to checkout.";
        checkoutUserBanner.textContent = "";
        reviewAuthHint.textContent = "Sign in to share a verified review.";
        reviewForm.hidden = true;
      }
    }

    function showAuthFeedback(message, isSuccess) {
      if (!message) {
        authFeedback.textContent = "";
        authFeedback.hidden = true;
        authFeedback.classList.remove("is-success");
        return;
      }
      authFeedback.textContent = message;
      authFeedback.classList.toggle("is-success", Boolean(isSuccess));
      authFeedback.hidden = false;
    }

    function switchAuthTab(mode) {
      const isLogin = mode !== "register";
      if (!isLogin && !registerEmail.value.trim() && loginEmail.value.trim()) {
        registerEmail.value = loginEmail.value.trim();
      }
      loginForm.hidden = !isLogin;
      registerForm.hidden = isLogin;
      authHeading.textContent = isLogin ? "Sign In" : "Create Account";
      authContextNote.textContent = isLogin
        ? "Sign in with your email and password to continue."
        : "Create a Daily Brew customer account to save delivery details and track orders.";
      showAuthFeedback("", false);
    }

    function wirePasswordToggle(btn, input) {
      btn.addEventListener("click", () => {
        const show = input.type === "password";
        input.type = show ? "text" : "password";
        btn.textContent = show ? "Hide" : "Show";
        btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
      });
    }

    async function fetchSessionUser() {
      const token = getAuthToken();
      if (!token) {
        currentUser = null;
        updateAuthUI();
        return null;
      }
      try {
        const res = await fetch("/api/auth/me", {
          headers: { Authorization: "Bearer " + token },
        });
        if (!res.ok) {
          setAuthToken("");
          currentUser = null;
          updateAuthUI();
          return null;
        }
        const data = await res.json();
        currentUser = data.user || null;
        updateAuthUI();
        return currentUser;
      } catch (_) {
        return currentUser;
      }
    }

    function handleAuthSuccess(data) {
      setAuthToken(data.token || "");
      currentUser = data.user || null;
      updateAuthUI();
      showAuthFeedback("", false);
      const nextView = pendingPostAuthView || (loadCart().length > 0 ? "checkout" : "products");
      pendingPostAuthView = null;
      if (nextView === "products") {
        showView("products", { showListing: true });
      } else {
        showView(nextView);
      }
    }

    function computeDiscountPreview(subtotal, codeText) {
      const clean = String(codeText || "").trim().toUpperCase();
      if (!clean || !activeOffer) return 0;
      const today = getTodayInIndia();
      const offerCode = String(activeOffer.code || "").toUpperCase();
      const activeToday =
        DATE_PATTERN.test(activeOffer.start_date || "") &&
        DATE_PATTERN.test(activeOffer.end_date || "") &&
        today >= activeOffer.start_date &&
        today <= activeOffer.end_date;
      if (activeToday && clean === offerCode && subtotal > 499) {
        return Math.round(subtotal * 0.15);
      }
      return 0;
    }

    function renderCheckoutSummary() {
      const cart = loadCart();
      checkoutSummaryItems.textContent = "";
      checkoutError.hidden = true;

      if (cart.length === 0) {
        const empty = document.createElement("p");
        empty.textContent = "Your cart is empty. Add cold brew bottles from the Shop before ordering.";
        checkoutSummaryItems.appendChild(empty);
        checkoutSubtotal.textContent = "₹0";
        checkoutDiscountRow.hidden = true;
        checkoutTotal.textContent = "₹0";
        placeOrderBtn.disabled = true;
        return;
      }

      placeOrderBtn.disabled = false;
      let subtotal = 0;
      for (const item of cart) {
        const lineTotal = Number(item.price || 0) * Number(item.qty || 0);
        subtotal += lineTotal;
        const row = document.createElement("div");
        row.className = "summary-item-row";
        const label = document.createElement("span");
        label.textContent = item.name + " × " + item.qty;
        const priceEl = document.createElement("strong");
        priceEl.textContent = "₹" + lineTotal;
        row.appendChild(label);
        row.appendChild(priceEl);
        checkoutSummaryItems.appendChild(row);
      }

      const discount = computeDiscountPreview(subtotal, checkoutCoupon.value);
      checkoutSubtotal.textContent = "₹" + subtotal;
      if (discount > 0) {
        checkoutDiscount.textContent = "−₹" + discount;
        checkoutDiscountRow.hidden = false;
      } else {
        checkoutDiscountRow.hidden = true;
      }
      checkoutTotal.textContent = "₹" + Math.max(0, subtotal - discount);
    }

    function renderConfirmation(order) {
      confirmationRef.textContent = order.order_ref || "";
      confirmationEmail.textContent =
        (order.delivery && order.delivery.full_name ? order.delivery.full_name + " · " : "") +
        (order.customer_email || "");
      const d = order.delivery || {};
      confirmationAddress.textContent =
        [d.address, d.city, d.pincode ? "PIN " + d.pincode : "", d.phone ? "Phone: " + d.phone : ""]
          .filter(Boolean)
          .join(", ");

      confirmationItems.textContent = "";
      for (const item of order.items || []) {
        const row = document.createElement("div");
        row.className = "summary-item-row";
        const label = document.createElement("span");
        label.textContent = item.name + " × " + item.qty;
        const priceEl = document.createElement("strong");
        priceEl.textContent = "₹" + item.line_total;
        row.appendChild(label);
        row.appendChild(priceEl);
        confirmationItems.appendChild(row);
      }

      confirmationSubtotal.textContent = "₹" + (order.subtotal_inr || 0);
      if (Number(order.discount_inr || 0) > 0) {
        confirmationDiscount.textContent = "−₹" + order.discount_inr + (order.coupon_code ? " (" + order.coupon_code + ")" : "");
        confirmationDiscountRow.hidden = false;
      } else {
        confirmationDiscountRow.hidden = true;
      }
      confirmationTotal.textContent = "₹" + (order.total_inr || 0);
    }

    function initialViewFromLocation() {
      const hashView = window.location.hash.replace("#", "").toLowerCase();
      if (VALID_VIEWS.includes(hashView)) return hashView;
      if (new URLSearchParams(window.location.search).get("product")) return "products";
      return "dashboard";
    }

    // ------------------------------------------------------------------ cart
    function loadCart() {
      try {
        const raw = localStorage.getItem(CART_STORAGE_KEY);
        const parsed = raw ? JSON.parse(raw) : [];
        return Array.isArray(parsed) ? parsed : [];
      } catch (_) {
        return [];
      }
    }

    function saveCart(cart) {
      try {
        localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cart));
      } catch (_) {
        // Ignore storage quota issues.
      }
    }

    function renderCart() {
      const cart = loadCart();
      const totalCount = cart.reduce((sum, item) => sum + Number(item.qty || 0), 0);
      const totalAmount = cart.reduce(
        (sum, item) => sum + Number(item.price || 0) * Number(item.qty || 0),
        0
      );
      cartCount.textContent = String(totalCount);
      cartItems.textContent = "";

      if (cart.length === 0) {
        const empty = document.createElement("p");
        empty.textContent = "Your cart is empty.";
        cartItems.appendChild(empty);
        cartFooter.hidden = true;
        return;
      }

      for (const item of cart) {
        const row = document.createElement("div");
        row.className = "cart-item";

        const info = document.createElement("div");
        info.className = "cart-item-info";
        const title = document.createElement("p");
        title.className = "cart-item-name";
        title.textContent = item.name;
        const priceLine = document.createElement("p");
        priceLine.className = "cart-item-price";
        priceLine.textContent =
          (item.currency || "₹") +
          item.price +
          " × " +
          item.qty +
          " = " +
          (item.currency || "₹") +
          item.price * item.qty;
        info.appendChild(title);
        info.appendChild(priceLine);

        const actions = document.createElement("div");
        actions.className = "cart-item-actions";

        const decBtn = document.createElement("button");
        decBtn.type = "button";
        decBtn.className = "btn-secondary";
        decBtn.textContent = "−";
        decBtn.setAttribute("aria-label", "Decrease " + item.name + " quantity");
        decBtn.onclick = () => {
          const next = loadCart()
            .map((c) => (c.slug === item.slug ? { ...c, qty: c.qty - 1 } : c))
            .filter((c) => c.qty > 0);
          saveCart(next);
          renderCart();
        };

        const qtyText = document.createElement("span");
        qtyText.textContent = String(item.qty);

        const incBtn = document.createElement("button");
        incBtn.type = "button";
        incBtn.className = "btn-secondary";
        incBtn.textContent = "+";
        incBtn.setAttribute("aria-label", "Increase " + item.name + " quantity");
        incBtn.onclick = () => {
          const next = loadCart().map((c) =>
            c.slug === item.slug ? { ...c, qty: Math.min(20, c.qty + 1) } : c
          );
          saveCart(next);
          renderCart();
        };

        const remBtn = document.createElement("button");
        remBtn.type = "button";
        remBtn.className = "btn-secondary";
        remBtn.textContent = "Remove";
        remBtn.onclick = () => {
          const next = loadCart().filter((c) => c.slug !== item.slug);
          saveCart(next);
          renderCart();
        };

        actions.appendChild(decBtn);
        actions.appendChild(qtyText);
        actions.appendChild(incBtn);
        actions.appendChild(remBtn);

        row.appendChild(info);
        row.appendChild(actions);
        cartItems.appendChild(row);
      }

      cartSubtotal.textContent = "₹" + totalAmount;
      cartFooter.hidden = false;
    }

    // ------------------------------------------------------------------ offer banner & offers view
    function renderOffers(offer) {
      activeOffer = offer || null;
      if (!offer || !DATE_PATTERN.test(offer.start_date || "") || !DATE_PATTERN.test(offer.end_date || "")) {
        offerBanner.hidden = true;
        dashboardOfferStatus.textContent = "No offers available.";
        dashboardOfferCodeRow.hidden = true;
        offerPageStatusBadge.textContent = "Unavailable";
        offerPageTitle.textContent = "No offers available.";
        offerPageNote.textContent = "Check back soon for upcoming seasonal promotions.";
        offerPageDates.textContent = "";
        offerPageCodeWrap.hidden = true;
        return;
      }

      const today = getTodayInIndia();
      const isActive = today >= offer.start_date && today <= offer.end_date;

      if (isActive) {
        offerBannerTitle.textContent = offer.title || "";
        offerBannerCode.textContent = offer.code || "";
        offerBannerNote.textContent = offer.note || "";
        copyBannerCodeBtn.onclick = () => copyCodeWithFeedback(copyBannerCodeBtn, offer.code || "");
        offerBanner.hidden = false;

        dashboardOfferStatus.textContent = (offer.title || "") + " — " + (offer.note || "");
        dashboardOfferCode.textContent = offer.code || "";
        dashboardCopyOfferBtn.onclick = () => copyCodeWithFeedback(dashboardCopyOfferBtn, offer.code || "");
        dashboardOfferCodeRow.hidden = false;

        offerPageStatusBadge.textContent = "Active Today (" + today + ")";
        offerPageCodeWrap.hidden = false;
      } else {
        offerBanner.hidden = true;
        dashboardOfferStatus.textContent =
          "Scheduled offer (" + offer.start_date + " to " + offer.end_date + ") is not active today.";
        dashboardOfferCodeRow.hidden = true;

        offerPageStatusBadge.textContent = today < offer.start_date ? "Upcoming Offer" : "Expired Offer";
        offerPageCodeWrap.hidden = true;
      }

      offerPageTitle.textContent = offer.title || "";
      offerPageNote.textContent = offer.note || "";
      offerPageDates.textContent = "Valid dates (IST): " + offer.start_date + " to " + offer.end_date;
      offerPageCode.textContent = offer.code || "";
      offerPageCopyBtn.onclick = () => copyCodeWithFeedback(offerPageCopyBtn, offer.code || "");
    }

    // ------------------------------------------------------------------ product cards & detail
    function buildEditorialProductCard(product) {
      const cur = product.currency || "₹";
      const price = Number(product.price || 0);
      const mrp = Number(product.mrp || 0);
      const discountPct = mrp > price && mrp > 0 ? Math.round(((mrp - price) / mrp) * 100) : 0;

      const card = document.createElement("article");
      card.className = "editorial-product-card";

      const media = document.createElement("div");
      media.className = "editorial-card-media";
      const img = document.createElement("img");
      img.className = "editorial-card-photo";
      img.src = storefrontAssetUrl(product.image);
      img.alt = product.name || "Daily Brew Cold Brew";
      media.appendChild(img);

      const body = document.createElement("div");
      body.className = "editorial-card-body";

      const eyebrow = document.createElement("span");
      eyebrow.className = "eyebrow-label";
      eyebrow.textContent = product.badge || "Cold Brew";

      const title = document.createElement("h3");
      title.className = "editorial-card-title";
      title.textContent = product.name || "";

      const desc = document.createElement("p");
      desc.className = "editorial-card-desc";
      desc.textContent = product.description || "";

      const meta = document.createElement("div");
      meta.className = "editorial-card-meta";
      const pSpan = document.createElement("span");
      pSpan.className = "card-price";
      pSpan.textContent = cur + price;
      meta.appendChild(pSpan);
      if (mrp > price) {
        const mSpan = document.createElement("span");
        mSpan.className = "card-mrp";
        mSpan.textContent = cur + mrp;
        meta.appendChild(mSpan);
      }
      if (discountPct > 0) {
        const dSpan = document.createElement("span");
        dSpan.className = "card-discount";
        dSpan.textContent = discountPct + "% Off";
        meta.appendChild(dSpan);
      }

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn-secondary";
      btn.textContent = "View Product";
      btn.onclick = () => {
        selectProduct(product.slug);
        showView("products", { showDetail: true });
      };

      body.appendChild(eyebrow);
      body.appendChild(title);
      body.appendChild(desc);
      body.appendChild(meta);
      body.appendChild(btn);

      card.appendChild(media);
      card.appendChild(body);
      return card;
    }

    function renderCatalogViews(products) {
      dashboardProductsGrid.textContent = "";
      shopProductsGrid.textContent = "";
      dashboardReviewsGrid.textContent = "";

      shopProductCount.textContent = products.length + (products.length === 1 ? " Product" : " Products");

      if (products.length === 0) {
        const dashEmpty = document.createElement("p");
        dashEmpty.className = "empty-state-msg";
        dashEmpty.textContent = "No products available.";
        dashboardProductsGrid.appendChild(dashEmpty);

        const shopEmpty = document.createElement("p");
        shopEmpty.className = "empty-state-msg";
        shopEmpty.textContent = "No products available.";
        shopProductsGrid.appendChild(shopEmpty);

        const revEmpty = document.createElement("p");
        revEmpty.className = "empty-state-msg";
        revEmpty.textContent = "No reviews available yet.";
        dashboardReviewsGrid.appendChild(revEmpty);
        return;
      }

      const collectedReviews = [];
      for (const product of products) {
        dashboardProductsGrid.appendChild(buildEditorialProductCard(product));
        shopProductsGrid.appendChild(buildEditorialProductCard(product));
        for (const rev of product.reviews || []) {
          if (collectedReviews.length < 3) {
            collectedReviews.push(rev);
          }
        }
      }

      if (collectedReviews.length === 0) {
        const revEmpty = document.createElement("p");
        revEmpty.className = "empty-state-msg";
        revEmpty.textContent = "No reviews available yet.";
        dashboardReviewsGrid.appendChild(revEmpty);
        return;
      }

      for (const rev of collectedReviews) {
        const card = document.createElement("article");
        card.className = "review-card";
        const header = document.createElement("div");
        header.className = "review-header";
        const author = document.createElement("span");
        author.className = "review-author";
        author.textContent = rev.author || "Customer";
        const rating = document.createElement("span");
        rating.className = "review-rating";
        rating.textContent = rev.rating + " / 5";
        header.appendChild(author);
        header.appendChild(rating);
        const comment = document.createElement("p");
        comment.className = "review-comment";
        comment.textContent = rev.comment || "";
        card.appendChild(header);
        card.appendChild(comment);
        dashboardReviewsGrid.appendChild(card);
      }
    }

    function renderProductSwitcher(products) {
      productSwitcher.textContent = "";
      for (const product of products) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "product-tab-btn" + (product.slug === selectedSlug ? " active" : "");
        btn.textContent = product.bottleLabel || product.name;
        btn.onclick = () => selectProduct(product.slug);
        productSwitcher.appendChild(btn);
      }
    }

    function showProductError(title, message) {
      productErrorTitle.textContent = title;
      productErrorMessage.textContent = message;
      productContent.hidden = true;
      productErrorState.hidden = false;
    }

    function renderProductDetail(product) {
      const currency = product.currency || "₹";
      const price = Number(product.price || 0);
      const mrp = Number(product.mrp || 0);
      const discountPct = mrp > price && mrp > 0 ? Math.round(((mrp - price) / mrp) * 100) : 0;

      const galleryList =
        Array.isArray(product.gallery) && product.gallery.length > 0
          ? product.gallery
          : [product.image || "assets/classic-cold-brew.jpg"];

      productMainImage.src = storefrontAssetUrl(galleryList[0]);
      productMainImage.alt = product.name || "Daily Brew Cold Brew";

      productGallery.textContent = "";
      galleryList.forEach((imgPath, idx) => {
        const tBtn = document.createElement("button");
        tBtn.type = "button";
        tBtn.className = "thumb-btn" + (idx === 0 ? " active" : "");
        tBtn.setAttribute("aria-label", "View image " + (idx + 1));
        const tImg = document.createElement("img");
        tImg.className = "thumb-img";
        tImg.src = storefrontAssetUrl(imgPath);
        tImg.alt = (product.name || "Product") + " view " + (idx + 1);
        tBtn.appendChild(tImg);
        tBtn.onclick = () => {
          productMainImage.src = storefrontAssetUrl(imgPath);
          const allThumbs = productGallery.querySelectorAll(".thumb-btn");
          for (const node of allThumbs) node.classList.remove("active");
          tBtn.classList.add("active");
        };
        productGallery.appendChild(tBtn);
      });

      packInfo.textContent = product.pack_info || "";
      productBadge.textContent = product.badge || "";
      productName.textContent = product.name || "";
      productSubtitle.textContent = product.subtitle || "";
      productPrice.textContent = currency + price;
      productMrp.textContent = mrp > price ? "MRP " + currency + mrp : "";
      productDiscount.textContent =
        discountPct > 0 ? discountPct + "% Off (Save " + currency + (mrp - price) + ")" : "";
      productDiscount.hidden = discountPct <= 0;
      productDescription.textContent = product.description || "";
      nutritionNote.textContent = product.nutrition_note || "";

      benefitsList.textContent = "";
      for (const item of product.benefits || []) {
        const card = document.createElement("article");
        card.className = "benefit-card";
        const h4 = document.createElement("h4");
        h4.textContent = item.title || "";
        const p = document.createElement("p");
        p.textContent = item.detail || "";
        card.appendChild(h4);
        card.appendChild(p);
        benefitsList.appendChild(card);
      }

      ingredientsList.textContent = "";
      for (const ing of product.ingredients || []) {
        const li = document.createElement("li");
        li.textContent = ing;
        ingredientsList.appendChild(li);
      }

      serveList.textContent = "";
      for (const step of product.how_to_serve || []) {
        const li = document.createElement("li");
        li.textContent = step;
        serveList.appendChild(li);
      }

      faqList.textContent = "";
      for (const faq of product.faqs || []) {
        const details = document.createElement("details");
        details.className = "faq-item";
        const summary = document.createElement("summary");
        summary.textContent = faq.q || "";
        const ans = document.createElement("p");
        ans.textContent = faq.a || "";
        details.appendChild(summary);
        details.appendChild(ans);
        faqList.appendChild(details);
      }

      reviewsList.textContent = "";
      const productReviews = Array.isArray(product.reviews) ? product.reviews : [];
      if (productReviews.length === 0) {
        const revEmpty = document.createElement("p");
        revEmpty.className = "empty-state-msg";
        revEmpty.textContent = "No reviews available yet.";
        reviewsList.appendChild(revEmpty);
      }
      for (const rev of productReviews) {
        const card = document.createElement("article");
        card.className = "review-card";
        const header = document.createElement("div");
        header.className = "review-header";
        const author = document.createElement("span");
        author.className = "review-author";
        author.textContent = rev.author || "Customer";
        const rating = document.createElement("span");
        rating.className = "review-rating";
        rating.textContent = rev.rating + " / 5";
        header.appendChild(author);
        header.appendChild(rating);
        const comment = document.createElement("p");
        comment.className = "review-comment";
        comment.textContent = rev.comment || "";
        card.appendChild(header);
        card.appendChild(comment);
        reviewsList.appendChild(card);
      }
      reviewFeedback.hidden = true;
      reviewComposeBox.hidden = false;

      currentQty = 1;
      cartFeedback.hidden = true;

      function updateAddBtn() {
        qtyValue.textContent = String(currentQty);
        addToCartBtn.textContent = "Add to Cart · " + currency + price * currentQty;
      }

      qtyDec.onclick = () => {
        if (currentQty > 1) {
          currentQty -= 1;
          updateAddBtn();
        }
      };
      qtyInc.onclick = () => {
        if (currentQty < 10) {
          currentQty += 1;
          updateAddBtn();
        }
      };
      addToCartBtn.onclick = () => {
        const cart = loadCart();
        const existing = cart.find((c) => c.slug === product.slug);
        if (existing) {
          existing.qty = Math.min(20, existing.qty + currentQty);
        } else {
          cart.push({
            slug: product.slug,
            name: product.name,
            price,
            currency,
            qty: currentQty,
          });
        }
        saveCart(cart);
        renderCart();
        cartFeedback.textContent =
          "Added " +
          currentQty +
          " × " +
          product.name +
          " (" +
          currency +
          price * currentQty +
          ") to your cart.";
        cartFeedback.hidden = false;
      };

      updateAddBtn();
      productErrorState.hidden = true;
      productContent.hidden = false;
    }

    async function selectProduct(slug) {
      if (!slug || !SLUG_PATTERN.test(slug)) {
        showProductError("Invalid Product", "The requested product identifier is invalid.");
        return;
      }
      selectedSlug = slug.toLowerCase();
      renderProductSwitcher(catalogProducts);

      try {
        const res = await fetch("/api/products/" + encodeURIComponent(selectedSlug));
        if (!res.ok) {
          showProductError("No products available.", "The requested product is not currently in the catalog.");
          return;
        }
        const data = await res.json();
        renderProductDetail(data.product || data);
      } catch (_) {
        showProductError("Load Error", "Unable to load product details from the backend API.");
      }
    }

    async function loadOrderHistory() {
      const token = getAuthToken();
      ordersList.textContent = "";
      if (!token) {
        const empty = document.createElement("p");
        empty.className = "empty-state-msg";
        empty.textContent = "Please sign in to view your orders.";
        ordersList.appendChild(empty);
        return;
      }
      try {
        const res = await fetch("/api/orders", {
          headers: { Authorization: "Bearer " + token },
        });
        if (res.status === 401) {
          setAuthToken("");
          currentUser = null;
          updateAuthUI();
          pendingPostAuthView = "orders";
          showView("auth");
          return;
        }
        const data = await res.json();
        const orders = Array.isArray(data.orders) ? data.orders : [];
        if (orders.length === 0) {
          const empty = document.createElement("p");
          empty.className = "empty-state-msg";
          empty.textContent = "No orders found.";
          ordersList.appendChild(empty);
          return;
        }
        for (const order of orders) {
          const card = document.createElement("article");
          card.className = "flow-card";

          const top = document.createElement("div");
          top.className = "review-header";
          const refEl = document.createElement("strong");
          refEl.textContent = "Order " + (order.order_ref || "");
          const dateEl = document.createElement("span");
          dateEl.textContent = order.created_at ? order.created_at.slice(0, 10) : "";
          top.appendChild(refEl);
          top.appendChild(dateEl);
          card.appendChild(top);

          const itemsWrap = document.createElement("div");
          itemsWrap.className = "confirmation-items";
          for (const item of order.items || []) {
            const row = document.createElement("div");
            row.className = "summary-item-row";
            const label = document.createElement("span");
            label.textContent = item.name + " × " + item.qty;
            const total = document.createElement("strong");
            total.textContent = "₹" + item.line_total;
            row.appendChild(label);
            row.appendChild(total);
            itemsWrap.appendChild(row);
          }
          card.appendChild(itemsWrap);

          const d = order.delivery || {};
          const addr = document.createElement("p");
          addr.className = "flow-subtext";
          addr.textContent =
            "Delivering to " +
            [d.full_name, d.address, d.city, d.pincode].filter(Boolean).join(", ");
          card.appendChild(addr);

          const totalRow = document.createElement("div");
          totalRow.className = "summary-row summary-grand-total";
          const tLabel = document.createElement("span");
          tLabel.textContent = order.coupon_code ? "Total (" + order.coupon_code + ")" : "Total";
          const tVal = document.createElement("strong");
          tVal.textContent = "₹" + (order.total_inr || 0);
          totalRow.appendChild(tLabel);
          totalRow.appendChild(tVal);
          card.appendChild(totalRow);

          ordersList.appendChild(card);
        }
      } catch (_) {
        const err = document.createElement("p");
        err.className = "empty-state-msg";
        err.textContent = "Unable to load order history from the server.";
        ordersList.appendChild(err);
      }
    }

    async function loadStorefrontData(options) {
      const opts = options || {};
      try {
        const offerRes = await fetch("/api/offer");
        if (offerRes.ok) {
          renderOffers(await offerRes.json());
        } else {
          renderOffers(null);
        }
      } catch (_) {
        renderOffers(null);
      }

      try {
        const catRes = await fetch("/api/products");
        if (catRes.ok) {
          const data = await catRes.json();
          catalogProducts = Array.isArray(data.products) ? data.products : [];
        }
      } catch (_) {
        catalogProducts = [];
      }

      renderCatalogViews(catalogProducts);

      if (catalogProducts.length === 0) {
        showProductError("No products available.", "No products available.");
        return;
      }

      const paramSlug = new URLSearchParams(window.location.search).get("product");
      const targetSlug = opts.preserveDetail
        ? selectedSlug
        : paramSlug || (catalogProducts[0] && catalogProducts[0].slug) || "classic-cold-brew";
      await selectProduct(targetSlug);

      if (!opts.preserveDetail) {
        if (paramSlug) {
          shopListingSection.hidden = true;
          productDetailWrap.hidden = false;
        } else {
          shopListingSection.hidden = false;
          productDetailWrap.hidden = true;
        }
      }
    }

    // ------------------------------------------------------------------ Brew Buddy chat (Part B)
    function formatTime(isoString) {
      const date = isoString ? new Date(isoString) : new Date();
      return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    }

    function defaultHistory() {
      return [
        {
          role: "bot",
          text: WELCOME_TEXT,
          timestamp: new Date().toISOString(),
        },
      ];
    }

    function loadHistory() {
      try {
        const raw = localStorage.getItem(CHAT_STORAGE_KEY);
        const parsed = raw ? JSON.parse(raw) : [];
        if (Array.isArray(parsed) && parsed.length > 0) {
          const valid = parsed.filter(
            (item) =>
              item &&
              (item.role === "user" || item.role === "bot") &&
              typeof item.text === "string" &&
              item.text.trim().length > 0
          );
          if (valid.length > 0) return valid;
        }
      } catch (_) {
        // Reset cleanly on invalid stored history.
      }
      return defaultHistory();
    }

    function saveHistory() {
      try {
        localStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(history));
      } catch (_) {
        // Ignore storage quota issues.
      }
    }

    function showError(msg) {
      errorBanner.textContent = msg;
      errorBanner.hidden = false;
    }

    function hideError() {
      errorBanner.hidden = true;
      errorBanner.textContent = "";
    }

    function scrollToBottom() {
      chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function unescapeMarkdown(text) {
      return String(text || "").replace(/\\([*_`~.#+-])/g, "$1");
    }

    function appendInlineFormatted(parent, lineText) {
      const tokenRe = /(\*\*[^*]+\*\*|\*[^*\n]+\*)/g;
      let lastIndex = 0;
      let match;
      while ((match = tokenRe.exec(lineText)) !== null) {
        if (match.index > lastIndex) {
          parent.appendChild(document.createTextNode(lineText.slice(lastIndex, match.index)));
        }
        const token = match[0];
        if (token.startsWith("**") && token.endsWith("**")) {
          const strong = document.createElement("strong");
          strong.textContent = token.slice(2, -2);
          parent.appendChild(strong);
        } else {
          const em = document.createElement("em");
          em.textContent = token.slice(1, -1);
          parent.appendChild(em);
        }
        lastIndex = tokenRe.lastIndex;
      }
      if (lastIndex < lineText.length) {
        parent.appendChild(document.createTextNode(lineText.slice(lastIndex)));
      }
    }

    function renderFormattedText(container, rawText) {
      container.textContent = "";
      const normalized = unescapeMarkdown(rawText).replace(/\r\n?/g, "\n");
      const lines = normalized.split("\n");
      let i = 0;

      while (i < lines.length) {
        const line = lines[i].trimEnd();
        if (!line.trim()) {
          i += 1;
          continue;
        }

        if (/^\s*\d+\.\s+/.test(line)) {
          const ol = document.createElement("ol");
          ol.className = "md-list";
          while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
            const li = document.createElement("li");
            appendInlineFormatted(li, lines[i].replace(/^\s*\d+\.\s+/, "").trim());
            ol.appendChild(li);
            i += 1;
          }
          container.appendChild(ol);
          continue;
        }

        if (/^\s*[-*•]\s+/.test(line)) {
          const ul = document.createElement("ul");
          ul.className = "md-list";
          while (i < lines.length && /^\s*[-*•]\s+/.test(lines[i])) {
            const li = document.createElement("li");
            appendInlineFormatted(li, lines[i].replace(/^\s*[-*•]\s+/, "").trim());
            ul.appendChild(li);
            i += 1;
          }
          container.appendChild(ul);
          continue;
        }

        const p = document.createElement("p");
        p.className = "md-paragraph";
        let firstLine = true;
        while (
          i < lines.length &&
          lines[i].trim() &&
          !/^\s*\d+\.\s+/.test(lines[i]) &&
          !/^\s*[-*•]\s+/.test(lines[i])
        ) {
          if (!firstLine) {
            p.appendChild(document.createElement("br"));
          }
          appendInlineFormatted(p, lines[i].trim());
          firstLine = false;
          i += 1;
        }
        container.appendChild(p);
      }
    }

    function createMessageElement(entry) {
      const row = document.createElement("div");
      row.className = "message-row " + (entry.role === "user" ? "user" : "bot");

      const bubble = document.createElement("div");
      bubble.className = "bubble";
      if (entry.role === "bot") {
        renderFormattedText(bubble, entry.text);
      } else {
        bubble.textContent = entry.text;
      }
      row.appendChild(bubble);

      const meta = document.createElement("div");
      meta.className = "message-meta";
      const timeSpan = document.createElement("span");
      timeSpan.textContent = formatTime(entry.timestamp);
      meta.appendChild(timeSpan);
      row.appendChild(meta);
      return row;
    }

    function renderHistory() {
      chatMessages.textContent = "";
      for (const entry of history) {
        chatMessages.appendChild(createMessageElement(entry));
      }
      scrollToBottom();
    }

    function showTyping() {
      if (typingNode) return;
      const row = document.createElement("div");
      row.className = "message-row bot";
      const bubble = document.createElement("div");
      bubble.className = "typing-bubble";
      bubble.setAttribute("aria-label", "Brew Buddy is typing");
      for (let i = 0; i < 3; i += 1) {
        const dot = document.createElement("span");
        dot.className = "typing-dot";
        bubble.appendChild(dot);
      }
      row.appendChild(bubble);
      typingNode = row;
      chatMessages.appendChild(row);
      scrollToBottom();
    }

    function hideTyping() {
      if (!typingNode) return;
      typingNode.remove();
      typingNode = null;
    }

    function setBusy(busy) {
      isSending = busy;
      sendBtn.disabled = busy;
      messageInput.disabled = busy;
      clearChatBtn.disabled = busy;
      const chips = quickPrompts.querySelectorAll(".prompt-chip");
      for (const chip of chips) {
        chip.disabled = busy;
      }
    }

    function autoResizeInput() {
      messageInput.style.height = "auto";
      messageInput.style.height = Math.min(messageInput.scrollHeight, 130) + "px";
    }

    async function sendMessage(rawText) {
      if (isSending) return;
      const text = rawText.trim();
      if (!text) {
        showError("Please type a question before sending.");
        messageInput.focus();
        return;
      }

      hideError();
      const userEntry = {
        role: "user",
        text,
        timestamp: new Date().toISOString(),
      };
      history.push(userEntry);
      saveHistory();
      chatMessages.appendChild(createMessageElement(userEntry));
      scrollToBottom();

      messageInput.value = "";
      autoResizeInput();
      setBusy(true);
      showTyping();

      const controller = new AbortController();
      const timeoutId = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text }),
          signal: controller.signal,
        });
        const rawBody = await res.text();
        let data;
        try {
          data = JSON.parse(rawBody);
        } catch (parseErr) {
          console.error("Non-JSON response from /api/chat:", res.status, rawBody, parseErr);
          throw new Error(
            "Server returned an invalid response (" + res.status + "). Make sure chat_server.py is running."
          );
        }

        if (!res.ok) {
          throw new Error(data.error || "Unable to get a response right now.");
        }
        if (!data || typeof data.answer !== "string" || !data.answer.trim()) {
          console.error("Empty answer payload from /api/chat:", data);
          throw new Error("Brew Buddy returned an empty reply. Please try again.");
        }

        const botEntry = {
          role: "bot",
          text: data.answer,
          timestamp: new Date().toISOString(),
        };
        hideTyping();
        history.push(botEntry);
        saveHistory();
        chatMessages.appendChild(createMessageElement(botEntry));
        scrollToBottom();
      } catch (err) {
        console.error("Chat request failed:", err);
        hideTyping();
        if (err && err.name === "AbortError") {
          showError("Request timed out waiting for Brew Buddy. Please try again.");
        } else {
          showError((err && err.message) || "Network error. Please check the server and try again.");
        }
      } finally {
        window.clearTimeout(timeoutId);
        setBusy(false);
        messageInput.focus();
      }
    }

    // ------------------------------------------------------------------ event bindings
    mainNav.addEventListener("click", (event) => {
      const btn = event.target.closest(".nav-btn");
      if (!btn) return;
      const nav = btn.dataset.nav || "dashboard";
      showView(nav, nav === "products" ? { showListing: true } : undefined);
    });

    navToggleBtn.addEventListener("click", () => {
      const open = mainNav.classList.toggle("open");
      navToggleBtn.setAttribute("aria-expanded", String(open));
    });

    brandHomeLink.addEventListener("click", (event) => {
      event.preventDefault();
      showView("dashboard");
    });

    headerChatBtn.addEventListener("click", () => showView("chat"));
    heroShopBtn.addEventListener("click", () => showView("products", { showListing: true }));
    heroChatBtn.addEventListener("click", () => showView("chat"));
    dashboardSeeAllBtn.addEventListener("click", () => showView("products", { showListing: true }));
    dashboardViewOffersBtn.addEventListener("click", () => showView("offers"));
    dashboardAboutBtn.addEventListener("click", () => showView("about"));
    dashboardOpenChatBtn.addEventListener("click", () => showView("chat"));
    offerShopBtn.addEventListener("click", () => showView("products", { showListing: true }));
    aboutChatBtn.addEventListener("click", () => showView("chat"));
    backToShopBtn.addEventListener("click", () => showView("products", { showListing: true }));

    document.querySelectorAll("[data-footer-nav]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const nav = btn.dataset.footerNav || "dashboard";
        showView(nav, nav === "products" ? { showListing: true } : undefined);
      });
    });

    document.querySelectorAll("[data-footer-product]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const slug = btn.dataset.footerProduct || "classic-cold-brew";
        selectProduct(slug);
        showView("products", { showDetail: true });
      });
    });

    cartToggleBtn.addEventListener("click", () => {
      cartDrawer.hidden = !cartDrawer.hidden;
      cartToggleBtn.setAttribute("aria-expanded", String(!cartDrawer.hidden));
    });
    closeCartBtn.addEventListener("click", () => {
      cartDrawer.hidden = true;
      cartToggleBtn.setAttribute("aria-expanded", "false");
    });
    clearCartBtn.addEventListener("click", () => {
      saveCart([]);
      renderCart();
      renderCheckoutSummary();
    });

    checkoutBtn.addEventListener("click", async () => {
      const cart = loadCart();
      cartDrawer.hidden = true;
      cartToggleBtn.setAttribute("aria-expanded", "false");
      if (cart.length === 0) return;

      await fetchSessionUser();
      if (!currentUser) {
        pendingPostAuthView = "checkout";
        authContextNote.textContent =
          "Sign in or create an account to place your order. Your cart items stay saved.";
        switchAuthTab("login");
        showAuthFeedback("Please sign in or register before checkout.", false);
        showView("auth");
        return;
      }
      showView("checkout");
    });

    headerAuthBtn.addEventListener("click", () => {
      if (currentUser) {
        if (loadCart().length > 0) {
          showView("checkout");
        } else {
          showView("products", { showListing: true });
        }
        return;
      }
      pendingPostAuthView = null;
      authContextNote.textContent =
        "Sign in or create a free customer account to place orders faster.";
      switchAuthTab("login");
      showView("auth");
    });

    headerOrdersBtn.addEventListener("click", () => showView("orders"));

    headerLogoutBtn.addEventListener("click", async () => {
      const token = getAuthToken();
      if (token) {
        try {
          await fetch("/api/auth/logout", {
            method: "POST",
            headers: { Authorization: "Bearer " + token },
          });
        } catch (_) {
          // Proceed with local sign-out even on transient network errors.
        }
      }
      setAuthToken("");
      currentUser = null;
      pendingPostAuthView = null;
      updateAuthUI();
      if (window.location.hash === "#checkout" || window.location.hash === "#orders") {
        showView("dashboard");
      }
    });

    switchToRegisterLink.addEventListener("click", () => switchAuthTab("register"));
    switchToLoginLink.addEventListener("click", () => switchAuthTab("login"));
    wirePasswordToggle(toggleLoginPwd, loginPassword);
    wirePasswordToggle(toggleRegisterPwd, registerPassword);
    authBackBtn.addEventListener("click", () => showView("products", { showListing: true }));
    checkoutBackToShopBtn.addEventListener("click", () => showView("products", { showListing: true }));
    ordersBackToShopBtn.addEventListener("click", () => showView("products", { showListing: true }));
    confirmationOrdersBtn.addEventListener("click", () => showView("orders"));
    confirmationShopBtn.addEventListener("click", () => showView("products", { showListing: true }));
    confirmationChatBtn.addEventListener("click", () => showView("chat"));

    reviewForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      reviewFeedback.hidden = true;
      reviewFeedback.classList.remove("is-success");
      const token = getAuthToken();
      if (!token) {
        pendingPostAuthView = "products";
        showView("auth");
        return;
      }
      const comment = reviewComment.value.trim();
      const rating = Number(reviewRating.value || 5);
      if (comment.length < 5) {
        reviewFeedback.textContent = "Please write at least 5 characters for your review.";
        reviewFeedback.hidden = false;
        return;
      }
      reviewSubmitBtn.disabled = true;
      try {
        const res = await fetch("/api/reviews", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: "Bearer " + token,
          },
          body: JSON.stringify({
            product_slug: selectedSlug,
            rating,
            comment,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          reviewFeedback.textContent = data.error || "Could not submit review.";
          reviewFeedback.hidden = false;
          return;
        }
        await loadStorefrontData({ preserveDetail: true });
        reviewComment.value = "";
        reviewFeedback.textContent = "Thank you! Your review has been published.";
        reviewFeedback.classList.add("is-success");
        reviewFeedback.hidden = false;
      } catch (_) {
        reviewFeedback.textContent = "Network error submitting review.";
        reviewFeedback.hidden = false;
      } finally {
        reviewSubmitBtn.disabled = false;
      }
    });

    loginForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const email = loginEmail.value.trim();
      const password = loginPassword.value;
      if (!email || !email.includes("@")) {
        showAuthFeedback("Please enter a valid email address.", false);
        return;
      }
      if (!password) {
        showAuthFeedback("Please enter your password.", false);
        return;
      }
      loginSubmitBtn.disabled = true;
      showAuthFeedback("", false);
      try {
        const res = await fetch("/api/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, password }),
        });
        const data = await res.json();
        if (!res.ok) {
          showAuthFeedback(data.error || "Sign in failed. Please check your details.", false);
          return;
        }
        loginPassword.value = "";
        handleAuthSuccess(data);
      } catch (_) {
        showAuthFeedback("Could not reach the server. Please try again.", false);
      } finally {
        loginSubmitBtn.disabled = false;
      }
    });

    registerForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const name = registerName.value.trim();
      const email = registerEmail.value.trim();
      const password = registerPassword.value;
      if (name.length < 2) {
        showAuthFeedback("Please enter your full name (at least 2 characters).", false);
        return;
      }
      if (!email || !email.includes("@") || !email.includes(".")) {
        showAuthFeedback("Please enter a valid email address.", false);
        return;
      }
      if (password.length < 6) {
        showAuthFeedback("Password must be at least 6 characters.", false);
        return;
      }
      registerSubmitBtn.disabled = true;
      showAuthFeedback("", false);
      try {
        const res = await fetch("/api/auth/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name, email, password }),
        });
        const data = await res.json();
        if (!res.ok) {
          showAuthFeedback(data.error || "Registration failed. Please check your details.", false);
          return;
        }
        registerPassword.value = "";
        handleAuthSuccess(data);
      } catch (_) {
        showAuthFeedback("Could not reach the server. Please try again.", false);
      } finally {
        registerSubmitBtn.disabled = false;
      }
    });

    checkoutCoupon.addEventListener("input", renderCheckoutSummary);

    checkoutForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      checkoutError.hidden = true;
      const cart = loadCart();
      if (cart.length === 0) {
        checkoutError.textContent = "Your cart is empty.";
        checkoutError.hidden = false;
        return;
      }
      const fullName = checkoutName.value.trim();
      const phone = checkoutPhone.value.replace(/\s+/g, "").trim();
      const address = checkoutAddress.value.trim();
      const city = checkoutCity.value.trim();
      const pincode = checkoutPincode.value.trim();
      const couponCode = checkoutCoupon.value.trim().toUpperCase();

      if (fullName.length < 2) {
        checkoutError.textContent = "Please enter the recipient's full name.";
        checkoutError.hidden = false;
        return;
      }
      if (!/^\+?\d{10,13}$/.test(phone)) {
        checkoutError.textContent = "Please enter a valid 10-digit mobile number.";
        checkoutError.hidden = false;
        return;
      }
      if (address.length < 6) {
        checkoutError.textContent = "Please enter your full street address.";
        checkoutError.hidden = false;
        return;
      }
      if (city.length < 2) {
        checkoutError.textContent = "Please enter your city.";
        checkoutError.hidden = false;
        return;
      }
      if (!/^\d{6}$/.test(pincode)) {
        checkoutError.textContent = "Please enter a valid 6-digit PIN code.";
        checkoutError.hidden = false;
        return;
      }

      const token = getAuthToken();
      if (!token) {
        pendingPostAuthView = "checkout";
        showView("auth");
        return;
      }

      placeOrderBtn.disabled = true;
      try {
        const res = await fetch("/api/orders", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: "Bearer " + token,
          },
          body: JSON.stringify({
            full_name: fullName,
            phone,
            address,
            city,
            pincode,
            coupon_code: couponCode,
            items: cart.map((c) => ({ slug: c.slug, qty: c.qty })),
          }),
        });
        const data = await res.json();
        if (res.status === 401) {
          setAuthToken("");
          currentUser = null;
          updateAuthUI();
          pendingPostAuthView = "checkout";
          showAuthFeedback("Your session expired. Please sign in again to place your order.", false);
          showView("auth");
          return;
        }
        if (!res.ok) {
          checkoutError.textContent = data.error || "Could not place order. Please review your details.";
          checkoutError.hidden = false;
          return;
        }
        saveCart([]);
        renderCart();
        checkoutCoupon.value = "";
        renderConfirmation(data.order || {});
        showView("confirmation");
      } catch (_) {
        checkoutError.textContent = "Network error while placing order. Please try again.";
        checkoutError.hidden = false;
      } finally {
        placeOrderBtn.disabled = false;
      }
    });

    chatForm.addEventListener("submit", (event) => {
      event.preventDefault();
      sendMessage(messageInput.value);
    });
    messageInput.addEventListener("input", autoResizeInput);
    messageInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage(messageInput.value);
      }
    });
    clearChatBtn.addEventListener("click", () => {
      if (isSending) return;
      hideError();
      history = defaultHistory();
      saveHistory();
      renderHistory();
      messageInput.focus();
    });
    quickPrompts.addEventListener("click", (event) => {
      const btn = event.target.closest(".prompt-chip");
      if (!btn || isSending) return;
      sidebar.classList.remove("open");
      sendMessage(btn.dataset.prompt || btn.textContent || "");
    });
    openSidebarBtn.addEventListener("click", () => sidebar.classList.add("open"));
    closeSidebarBtn.addEventListener("click", () => sidebar.classList.remove("open"));

    renderCart();
    renderHistory();
    loadStorefrontData().then(() => {
      renderCheckoutSummary();
    });
    fetchSessionUser().then(() => {
      showView(initialViewFromLocation());
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
