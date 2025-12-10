from django.core.mail import EmailMessage
from django.conf import settings

def send_order_confirmation_email(order, user_email, customer_name, contact_number, shipping_address, comments):
    """
    Send order confirmation email to the customer without using templates
    """
    subject = f'Order Confirmation - Order #{order.id}'
    from_email = settings.DEFAULT_FROM_EMAIL
    to_email = user_email
    
    # Get order items
    order_items = order.items.all()
    
    # Build email content
    items_list = ""
    total_amount = 0
    
    for item in order_items:
        item_total = item.price * item.quantity
        total_amount += item_total
        items_list += f"- {item.product.name} x {item.quantity}: ${item.price} each (${item_total})\n"
    
    # Email body
    email_body = f"""
Dear {customer_name},

Thank you for your order! We're pleased to confirm that we've received your order and it's being processed.

Order Details:
--------------
Order Number: #{order.id}
Order Date: {order.created_at.strftime('%B %d, %Y')}
Customer Name: {customer_name}
Contact Number: {contact_number}
Shipping Address: {shipping_address}

Order Items:
------------
{items_list}

Total Amount: ${order.total_amount}

Your order will be delivered within 30 minutes. If you have any questions about your order, please contact our customer service.

Additional Comments:
-------------------
{comments if comments else "None"}

Thank you for choosing our service!

This is an automated email, please do not reply to this message.
© {order.created_at.year} Your Company Name. All rights reserved.
    """
    
    # Create email
    email = EmailMessage(
        subject,
        email_body,
        from_email,
        [to_email],
        cc=['haseebrashid945@gmail.com']  # CC to the receiving email
    )
    
    # Send email
    email.send()
    
    return True