(function () {
  const DEFAULT_SLUG = "classic-cold-brew";
  const CART_STORAGE_KEY = "daily_brew_cart_v1";
  const SLUG_PATTERN = /^[a-z0-9-]+$/i;
  const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

  function getProductSlug() {
    const params = new URLSearchParams(window.location.search);
    const raw = (params.get("product") || DEFAULT_SLUG).trim();
    if (!SLUG_PATTERN.test(raw)) {
      return null;
    }
    return raw.toLowerCase();
  }

  function getTodayInIndia() {
    // Allow ?today=YYYY-MM-DD strictly on localhost / 127.0.0.1 for date-range testing.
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

  function showError(title, message) {
    const errorCard = document.getElementById("errorState");
    const content = document.getElementById("productContent");
    document.getElementById("errorTitle").textContent = title;
    document.getElementById("errorMessage").textContent = message;
    content.hidden = true;
    errorCard.hidden = false;
  }

  function markActiveNav(slug) {
    const links = document.querySelectorAll(".nav-link");
    for (const link of links) {
      if (link.dataset.slug === slug) {
        link.classList.add("active");
      } else {
        link.classList.remove("active");
      }
    }
  }

  function renderOfferBanner(offer) {
    const banner = document.getElementById("offerBanner");
    if (!offer || !DATE_PATTERN.test(offer.start_date || "") || !DATE_PATTERN.test(offer.end_date || "")) {
      banner.hidden = true;
      return;
    }

    const today = getTodayInIndia();
    const isActive = today >= offer.start_date && today <= offer.end_date;
    if (!isActive) {
      banner.hidden = true;
      return;
    }

    document.getElementById("offerTitle").textContent = offer.title || "";
    document.getElementById("offerCode").textContent = offer.code || "";
    document.getElementById("offerNote").textContent = offer.note || "";
    const copyBtn = document.getElementById("copyOfferBtn");
    copyBtn.textContent = "Copy Code";
    copyBtn.onclick = async () => {
      const code = offer.code || "";
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(code);
        }
        copyBtn.textContent = "Copied " + code;
      } catch (_) {
        copyBtn.textContent = "Code: " + code;
      }
      window.setTimeout(() => {
        copyBtn.textContent = "Copy Code";
      }, 2000);
    };
    banner.hidden = false;
  }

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
      // Ignore storage quota errors.
    }
  }

  function renderCart() {
    const cart = loadCart();
    const totalCount = cart.reduce((sum, item) => sum + Number(item.qty || 0), 0);
    const totalAmount = cart.reduce(
      (sum, item) => sum + Number(item.price || 0) * Number(item.qty || 0),
      0
    );
    document.getElementById("cartCount").textContent = String(totalCount);

    const itemsWrap = document.getElementById("cartItems");
    const footer = document.getElementById("cartFooter");
    itemsWrap.textContent = "";

    if (cart.length === 0) {
      const emptyMsg = document.createElement("p");
      emptyMsg.textContent = "Your cart is empty.";
      itemsWrap.appendChild(emptyMsg);
      footer.hidden = true;
      return;
    }

    for (const item of cart) {
      const row = document.createElement("div");
      row.className = "cart-item";

      const info = document.createElement("div");
      info.className = "cart-item-info";
      const name = document.createElement("p");
      name.className = "cart-item-name";
      name.textContent = item.name;
      const line = document.createElement("p");
      line.className = "cart-item-price";
      line.textContent =
        (item.currency || "₹") +
        item.price +
        " × " +
        item.qty +
        " = " +
        (item.currency || "₹") +
        item.price * item.qty;
      info.appendChild(name);
      info.appendChild(line);

      const actions = document.createElement("div");
      actions.className = "cart-item-actions";

      const dec = document.createElement("button");
      dec.type = "button";
      dec.className = "btn-secondary";
      dec.textContent = "−";
      dec.setAttribute("aria-label", "Decrease " + item.name + " quantity");
      dec.onclick = () => {
        const next = loadCart()
          .map((c) => (c.slug === item.slug ? { ...c, qty: c.qty - 1 } : c))
          .filter((c) => c.qty > 0);
        saveCart(next);
        renderCart();
      };

      const qty = document.createElement("span");
      qty.textContent = String(item.qty);

      const inc = document.createElement("button");
      inc.type = "button";
      inc.className = "btn-secondary";
      inc.textContent = "+";
      inc.setAttribute("aria-label", "Increase " + item.name + " quantity");
      inc.onclick = () => {
        const next = loadCart().map((c) =>
          c.slug === item.slug ? { ...c, qty: Math.min(20, c.qty + 1) } : c
        );
        saveCart(next);
        renderCart();
      };

      const rem = document.createElement("button");
      rem.type = "button";
      rem.className = "btn-secondary";
      rem.textContent = "Remove";
      rem.onclick = () => {
        const next = loadCart().filter((c) => c.slug !== item.slug);
        saveCart(next);
        renderCart();
      };

      actions.appendChild(dec);
      actions.appendChild(qty);
      actions.appendChild(inc);
      actions.appendChild(rem);

      row.appendChild(info);
      row.appendChild(actions);
      itemsWrap.appendChild(row);
    }

    document.getElementById("cartSubtotal").textContent = "₹" + totalAmount;
    footer.hidden = false;
  }

  function renderProduct(product) {
    const currency = product.currency || "₹";
    const price = Number(product.price || 0);
    const mrp = Number(product.mrp || 0);
    const discountPct = mrp > price && mrp > 0 ? Math.round(((mrp - price) / mrp) * 100) : 0;

    document.title = product.name + " — Daily Brew";
    const galleryList =
      Array.isArray(product.gallery) && product.gallery.length > 0
        ? product.gallery
        : [product.image || "assets/classic-cold-brew.jpg"];
    const mainImg = document.getElementById("productMainImage");
    mainImg.src = galleryList[0];
    mainImg.alt = product.name || "Daily Brew Cold Brew";

    const gallery = document.getElementById("productGallery");
    gallery.textContent = "";
    galleryList.forEach((imgPath, idx) => {
      const tBtn = document.createElement("button");
      tBtn.type = "button";
      tBtn.className = "thumb-btn" + (idx === 0 ? " active" : "");
      tBtn.setAttribute("aria-label", "View image " + (idx + 1));
      const tImg = document.createElement("img");
      tImg.className = "thumb-img";
      tImg.src = imgPath;
      tImg.alt = (product.name || "Product") + " view " + (idx + 1);
      tBtn.appendChild(tImg);
      tBtn.onclick = () => {
        mainImg.src = imgPath;
        gallery.querySelectorAll(".thumb-btn").forEach((n) => n.classList.remove("active"));
        tBtn.classList.add("active");
      };
      gallery.appendChild(tBtn);
    });

    document.getElementById("packInfo").textContent = product.pack_info || "";
    document.getElementById("productBadge").textContent = product.badge || "";
    document.getElementById("productName").textContent = product.name || "";
    document.getElementById("productSubtitle").textContent = product.subtitle || "";
    document.getElementById("productPrice").textContent = currency + price;
    document.getElementById("productMrp").textContent = mrp > price ? "MRP " + currency + mrp : "";
    document.getElementById("productDiscount").textContent =
      discountPct > 0 ? discountPct + "% OFF (Save " + currency + (mrp - price) + ")" : "";
    document.getElementById("productDiscount").hidden = discountPct <= 0;
    document.getElementById("productDescription").textContent = product.description || "";
    document.getElementById("nutritionNote").textContent = product.nutrition_note || "";

    const benefitsList = document.getElementById("benefitsList");
    benefitsList.textContent = "";
    for (const item of product.benefits || []) {
      const card = document.createElement("article");
      card.className = "benefit-card";
      const h3 = document.createElement("h3");
      h3.textContent = item.title || "";
      const p = document.createElement("p");
      p.textContent = item.detail || "";
      card.appendChild(h3);
      card.appendChild(p);
      benefitsList.appendChild(card);
    }

    const ingredientsList = document.getElementById("ingredientsList");
    ingredientsList.textContent = "";
    for (const ing of product.ingredients || []) {
      const li = document.createElement("li");
      li.textContent = ing;
      ingredientsList.appendChild(li);
    }

    const serveList = document.getElementById("serveList");
    serveList.textContent = "";
    for (const step of product.how_to_serve || []) {
      const li = document.createElement("li");
      li.textContent = step;
      serveList.appendChild(li);
    }

    const faqList = document.getElementById("faqList");
    faqList.textContent = "";
    for (const faq of product.faqs || []) {
      const details = document.createElement("details");
      details.className = "faq-item";
      const summary = document.createElement("summary");
      summary.textContent = faq.q || "";
      const answer = document.createElement("p");
      answer.textContent = faq.a || "";
      details.appendChild(summary);
      details.appendChild(answer);
      faqList.appendChild(details);
    }

    const reviewsList = document.getElementById("reviewsList");
    reviewsList.textContent = "";
    const reviews = Array.isArray(product.reviews) ? product.reviews : [];
    if (reviews.length === 0) {
      const emptyRev = document.createElement("p");
      emptyRev.textContent = "No reviews available yet.";
      reviewsList.appendChild(emptyRev);
    }
    for (const rev of reviews) {
      const card = document.createElement("article");
      card.className = "review-card";

      const header = document.createElement("div");
      header.className = "review-header";
      const author = document.createElement("span");
      author.className = "review-author";
      author.textContent = rev.author + (rev.city ? " · " + rev.city : "");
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

    let quantity = 1;
    const qtyValue = document.getElementById("qtyValue");
    const addBtn = document.getElementById("addToCartBtn");
    const feedback = document.getElementById("cartFeedback");

    function updateCartButton() {
      qtyValue.textContent = String(quantity);
      addBtn.textContent = "Add to Cart · " + currency + price * quantity;
    }

    document.getElementById("qtyDec").onclick = () => {
      if (quantity > 1) {
        quantity -= 1;
        updateCartButton();
      }
    };
    document.getElementById("qtyInc").onclick = () => {
      if (quantity < 10) {
        quantity += 1;
        updateCartButton();
      }
    };
    addBtn.onclick = () => {
      const cart = loadCart();
      const existing = cart.find((c) => c.slug === product.slug);
      if (existing) {
        existing.qty = Math.min(20, existing.qty + quantity);
      } else {
        cart.push({
          slug: product.slug,
          name: product.name,
          price,
          currency,
          qty: quantity,
        });
      }
      saveCart(cart);
      renderCart();
      feedback.textContent =
        "Added " +
        quantity +
        " × " +
        product.name +
        " (" +
        currency +
        price * quantity +
        ") to your cart.";
      feedback.hidden = false;
    };

    updateCartButton();
    document.getElementById("errorState").hidden = true;
    document.getElementById("productContent").hidden = false;
  }

  async function init() {
    const cartToggleBtn = document.getElementById("cartToggleBtn");
    const cartDrawer = document.getElementById("cartDrawer");
    cartToggleBtn.onclick = () => {
      cartDrawer.hidden = !cartDrawer.hidden;
      cartToggleBtn.setAttribute("aria-expanded", String(!cartDrawer.hidden));
    };
    document.getElementById("closeCartBtn").onclick = () => {
      cartDrawer.hidden = true;
      cartToggleBtn.setAttribute("aria-expanded", "false");
    };
    document.getElementById("clearCartBtn").onclick = () => {
      saveCart([]);
      renderCart();
    };
    renderCart();

    const slug = getProductSlug();
    if (!slug) {
      showError("Invalid Product URL", "The requested product identifier is invalid.");
      return;
    }
    markActiveNav(slug);

    try {
      const offerRes = await fetch("data/offer.json");
      if (offerRes.ok) {
        const offer = await offerRes.json();
        renderOfferBanner(offer);
      }
    } catch (_) {
      // Keep offer banner hidden if offer.json fails to load.
    }

    try {
      const prodRes = await fetch("data/" + encodeURIComponent(slug) + ".json");
      if (!prodRes.ok) {
        showError("Product Not Found", "We could not find product data for \"" + slug + "\".");
        return;
      }
      const product = await prodRes.json();
      renderProduct(product);
    } catch (_) {
      showError("Unable to Load Product", "Serve the storefront folder with python -m http.server and try again.");
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
