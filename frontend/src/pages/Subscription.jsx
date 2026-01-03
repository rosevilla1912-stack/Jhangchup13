import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { getSubscriptionPlans, getSubscriptionStatus, createCheckoutSession } from "../lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { Progress } from "../components/ui/progress";
import { Check, CreditCard, Clock, Zap, Building2, AlertCircle } from "lucide-react";
import axios from "axios";

const API_URL = process.env.REACT_APP_BACKEND_URL;

const Subscription = () => {
  const [searchParams] = useSearchParams();
  const [plans, setPlans] = useState({});
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [processingPlan, setProcessingPlan] = useState(null);
  const [razorpayConfigured, setRazorpayConfigured] = useState(false);

  useEffect(() => {
    fetchData();
    checkRazorpayStatus();
  }, []);

  const fetchData = async () => {
    try {
      const [plansRes, statusRes] = await Promise.all([
        getSubscriptionPlans(),
        getSubscriptionStatus()
      ]);
      setPlans(plansRes.data);
      setStatus(statusRes.data);
    } catch (error) {
      toast.error("Failed to load subscription data");
    } finally {
      setLoading(false);
    }
  };

  const checkRazorpayStatus = async () => {
    try {
      const token = localStorage.getItem("token");
      const response = await axios.get(`${API_URL}/api/subscription/razorpay-status`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setRazorpayConfigured(response.data.configured);
    } catch (error) {
      console.error("Failed to check Razorpay status");
    }
  };

  const loadRazorpayScript = () => {
    return new Promise((resolve) => {
      if (window.Razorpay) {
        resolve(true);
        return;
      }
      const script = document.createElement("script");
      script.src = "https://checkout.razorpay.com/v1/checkout.js";
      script.onload = () => resolve(true);
      script.onerror = () => resolve(false);
      document.body.appendChild(script);
    });
  };

  const handleSubscribe = async (plan) => {
    if (!razorpayConfigured) {
      toast.error("Payment gateway not configured. Please contact support.");
      return;
    }

    setProcessingPlan(plan);
    
    try {
      const scriptLoaded = await loadRazorpayScript();
      if (!scriptLoaded) {
        toast.error("Failed to load payment gateway");
        setProcessingPlan(null);
        return;
      }

      const response = await createCheckoutSession(plan);
      const orderData = response.data;

      const options = {
        key: orderData.key_id,
        amount: orderData.amount,
        currency: orderData.currency,
        name: "Booksetu",
        description: `${orderData.plan_name} Plan - Yearly Subscription`,
        order_id: orderData.order_id,
        handler: async function (response) {
          try {
            const token = localStorage.getItem("token");
            await axios.post(
              `${API_URL}/api/subscription/verify-payment`,
              {
                razorpay_order_id: response.razorpay_order_id,
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_signature: response.razorpay_signature,
              },
              { headers: { Authorization: `Bearer ${token}` } }
            );
            toast.success("Payment successful! Your subscription is now active.");
            fetchData();
          } catch (error) {
            toast.error("Payment verification failed. Please contact support.");
          }
          setProcessingPlan(null);
        },
        prefill: {
          name: orderData.user_name,
          email: orderData.user_email,
        },
        theme: {
          color: "#2d5a3d",
        },
        modal: {
          ondismiss: function () {
            setProcessingPlan(null);
          },
        },
      };

      const razorpay = new window.Razorpay(options);
      razorpay.on("payment.failed", function (response) {
        toast.error(`Payment failed: ${response.error.description}`);
        setProcessingPlan(null);
      });
      razorpay.open();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to create order");
      setProcessingPlan(null);
    }
  };

  const planFeatures = {
    basic: [
      "1 property",
      "Up to 10 rooms",
      "Owner only (no team)",
      "Booking calendar",
      "OTA integrations",
      "Invoice generation"
    ],
    professional: [
      "Unlimited properties",
      "Up to 50 rooms per property",
      "Unlimited team members",
      "All Basic features",
      "Priority support",
      "GST compliant invoices"
    ]
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8" data-testid="subscription-page">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Subscription</h1>
        <p className="text-muted-foreground mt-1">
          Manage your subscription and billing
        </p>
      </div>

      {/* Razorpay Not Configured Banner */}
      {!razorpayConfigured && (
        <Card className="bg-yellow-50 border-yellow-200">
          <CardContent className="p-4 flex items-center gap-3">
            <AlertCircle className="h-5 w-5 text-yellow-600" />
            <div>
              <p className="font-medium text-yellow-800">Payment Gateway Not Configured</p>
              <p className="text-sm text-yellow-700">
                Razorpay API keys are required to process payments. Please add RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET to the environment.
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Current Status */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <CreditCard className="h-5 w-5" />
                Current Plan
              </CardTitle>
              <CardDescription className="mt-1">
                Your subscription status and details
              </CardDescription>
            </div>
            {status?.status === "active" && (
              <Badge className="bg-green-100 text-green-700">
                <Check className="h-3 w-3 mr-1" />
                Active
              </Badge>
            )}
            {status?.status === "trial" && (
              <Badge className="bg-accent/20 text-accent-foreground">
                <Clock className="h-3 w-3 mr-1" />
                Free Trial
              </Badge>
            )}
          </div>
        </CardHeader>
        <CardContent>
          {status?.status === "trial" ? (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-muted-foreground">Trial Period</span>
                <span className="font-semibold">{status.days_remaining} days remaining</span>
              </div>
              <Progress value={((180 - status.days_remaining) / 180) * 100} className="h-2" />
              <p className="text-sm text-muted-foreground">
                Your free trial ends on {new Date(status.trial_ends_at).toLocaleDateString()}. 
                Subscribe to continue using Booksetu after your trial.
              </p>
            </div>
          ) : (
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-muted-foreground">Current Plan</span>
                <span className="font-semibold capitalize">{status?.plan || "None"}</span>
              </div>
              {plans[status?.plan] && (
                <div className="flex items-center justify-between">
                  <span className="text-muted-foreground">Yearly Cost</span>
                  <span className="font-semibold">₹{plans[status.plan].price.toLocaleString('en-IN')}/year</span>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Pricing Plans */}
      <div>
        <h2 className="text-2xl font-bold mb-6">Choose Your Plan</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {Object.entries(plans).map(([key, plan], index) => (
            <Card 
              key={key} 
              className={`relative overflow-hidden ${
                key === "professional" ? "border-primary shadow-lg" : ""
              }`}
            >
              {key === "professional" && (
                <div className="absolute top-0 right-0 bg-primary text-primary-foreground text-xs font-semibold px-3 py-1 rounded-bl-lg">
                  Popular
                </div>
              )}
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  {key === "basic" && <Building2 className="h-5 w-5" />}
                  {key === "professional" && <Zap className="h-5 w-5" />}
                  {plan.name}
                </CardTitle>
                <div className="mt-4">
                  <span className="text-4xl font-bold">₹{plan.price.toLocaleString('en-IN')}</span>
                  <span className="text-muted-foreground">/year</span>
                </div>
                <CardDescription>
                  {plan.rooms_limit === -1 ? "Unlimited rooms" : `Up to ${plan.rooms_limit} rooms`}
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="space-y-3 mb-6">
                  {planFeatures[key]?.map((feature, i) => (
                    <li key={i} className="flex items-center gap-2 text-sm">
                      <Check className="h-4 w-4 text-primary" />
                      {feature}
                    </li>
                  ))}
                </ul>
                <Button
                  className={`w-full rounded-full ${
                    key === "professional" ? "" : "bg-secondary text-secondary-foreground hover:bg-secondary/80"
                  }`}
                  onClick={() => handleSubscribe(key)}
                  disabled={processingPlan === key || status?.plan === key || !razorpayConfigured}
                  data-testid={`subscribe-${key}-btn`}
                >
                  {processingPlan === key ? (
                    <span className="flex items-center gap-2">
                      <div className="animate-spin rounded-full h-4 w-4 border-2 border-current border-t-transparent"></div>
                      Processing...
                    </span>
                  ) : status?.plan === key ? (
                    "Current Plan"
                  ) : (
                    "Subscribe with UPI/Card"
                  )}
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>

      {/* Payment Methods Info */}
      <Card className="bg-muted/30">
        <CardContent className="p-4">
          <div className="flex items-center gap-3">
            <CreditCard className="h-5 w-5 text-muted-foreground" />
            <div>
              <p className="font-medium">Secure Payments via Razorpay</p>
              <p className="text-sm text-muted-foreground">
                We accept UPI, Credit/Debit Cards, Net Banking, and Wallets
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* FAQ */}
      <Card>
        <CardHeader>
          <CardTitle>Frequently Asked Questions</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <h4 className="font-semibold mb-1">Can I upgrade or downgrade my plan?</h4>
            <p className="text-sm text-muted-foreground">
              Yes, you can change your plan at any time. Changes take effect immediately.
            </p>
          </div>
          <div>
            <h4 className="font-semibold mb-1">What happens after my free trial?</h4>
            <p className="text-sm text-muted-foreground">
              After your 6-month free trial, you'll need to subscribe to continue using Booksetu. 
              Your data will be preserved.
            </p>
          </div>
          <div>
            <h4 className="font-semibold mb-1">Is there a contract?</h4>
            <p className="text-sm text-muted-foreground">
              No contracts. Cancel anytime with no cancellation fees.
            </p>
          </div>
          <div>
            <h4 className="font-semibold mb-1">What payment methods are accepted?</h4>
            <p className="text-sm text-muted-foreground">
              We accept UPI (Google Pay, PhonePe, Paytm), Credit/Debit Cards, Net Banking, and popular wallets via Razorpay.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default Subscription;
