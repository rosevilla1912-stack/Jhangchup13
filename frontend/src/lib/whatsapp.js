// WhatsApp utility for sending booking and invoice messages

/**
 * Format phone number for WhatsApp (removes spaces, adds country code if missing)
 */
export const formatPhoneForWhatsApp = (phone) => {
  if (!phone) return null;
  
  // Remove all non-digit characters except +
  let cleaned = phone.replace(/[^\d+]/g, '');
  
  // If starts with 0, assume Indian number and replace with +91
  if (cleaned.startsWith('0')) {
    cleaned = '+91' + cleaned.slice(1);
  }
  
  // If no country code (doesn't start with +), assume Indian (+91)
  if (!cleaned.startsWith('+')) {
    cleaned = '+91' + cleaned;
  }
  
  // Remove the + for WhatsApp URL
  return cleaned.replace('+', '');
};

/**
 * Generate WhatsApp message for booking confirmation
 */
export const generateBookingMessage = (booking, roomName, propertyName) => {
  const checkIn = new Date(booking.check_in).toLocaleDateString('en-IN', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  });
  const checkOut = new Date(booking.check_out).toLocaleDateString('en-IN', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  });

  const message = `🏨 *Booking Confirmation*
━━━━━━━━━━━━━━━
*${propertyName}*

Dear *${booking.guest_name}*,

Your booking has been confirmed! ✅

📋 *Booking Details:*
• Room: ${roomName}
• Check-in: ${checkIn}
• Check-out: ${checkOut}
• Guests: ${booking.num_guests}
• Total: ₹${booking.total_amount.toLocaleString('en-IN')}

${booking.special_requests ? `📝 *Special Requests:*\n${booking.special_requests}\n` : ''}
Thank you for choosing ${propertyName}! We look forward to hosting you.

_Powered by Booksetu_`;

  return encodeURIComponent(message);
};

/**
 * Generate WhatsApp message for invoice
 */
export const generateInvoiceMessage = (invoice, propertyName, propertyGstin) => {
  const invoiceDate = new Date(invoice.created_at).toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  });

  const itemsList = invoice.items?.map((item, i) => 
    `${i + 1}. ${item.description} - ₹${item.amount.toLocaleString('en-IN')}`
  ).join('\n') || '';

  const subtotal = invoice.items?.reduce((sum, item) => sum + item.amount, 0) || 0;
  const gstAmount = invoice.gst_enabled ? (subtotal * (invoice.gst_rate || 18) / 100) : 0;
  const total = subtotal + gstAmount;

  let message = `📄 *Invoice from ${propertyName}*
━━━━━━━━━━━━━━━
Invoice #: ${invoice.invoice_number || invoice.id.slice(0, 8).toUpperCase()}
Date: ${invoiceDate}
${invoice.gstin ? `GSTIN: ${invoice.gstin}` : ''}
${propertyGstin ? `Our GSTIN: ${propertyGstin}` : ''}

*Items:*
${itemsList}

━━━━━━━━━━━━━━━
Subtotal: ₹${subtotal.toLocaleString('en-IN')}`;

  if (invoice.gst_enabled) {
    message += `
GST (${invoice.gst_rate || 18}%): ₹${gstAmount.toLocaleString('en-IN')}`;
  }

  message += `
*Total: ₹${total.toLocaleString('en-IN')}*

Status: ${invoice.status?.toUpperCase() || 'PENDING'}

Thank you for your business! 🙏

_Powered by Booksetu_`;

  return encodeURIComponent(message);
};

/**
 * Open WhatsApp with pre-filled message
 */
export const sendWhatsAppMessage = (phone, message) => {
  const formattedPhone = formatPhoneForWhatsApp(phone);
  
  if (!formattedPhone) {
    return { success: false, error: 'No phone number provided' };
  }
  
  const whatsappUrl = `https://wa.me/${formattedPhone}?text=${message}`;
  window.open(whatsappUrl, '_blank');
  
  return { success: true };
};

/**
 * Send booking confirmation via WhatsApp
 */
export const sendBookingWhatsApp = (booking, roomName, propertyName, guestPhone) => {
  const phone = guestPhone || booking.guest_phone;
  const message = generateBookingMessage(booking, roomName, propertyName);
  return sendWhatsAppMessage(phone, message);
};

/**
 * Send invoice via WhatsApp
 */
export const sendInvoiceWhatsApp = (invoice, propertyName, propertyGstin, guestPhone) => {
  const message = generateInvoiceMessage(invoice, propertyName, propertyGstin);
  return sendWhatsAppMessage(guestPhone, message);
};
