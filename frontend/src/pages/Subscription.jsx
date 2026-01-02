import { useState, useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { getSubscriptionPlans, getSubscriptionStatus, createCheckoutSession, getCheckoutStatus } from "../lib/api";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { Progress } from "../components/ui/progress";
import { Check, CreditCard, Clock, Zap, Shield, Building2 } from "lucide-react";

const Subscription = () => {
  const [searchParams] = useSearchParams();
  const [plans, setPlans] = useState({});
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [processingPlan, setProcessingPlan] = useState(null);
  const [checkingPayment, setCheckingPayment] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    const sessionId = searchParams.get("session_id");
    if (sessionId) {
      pollPaymentStatus(sessionId);
    }
  }, [searchParams]);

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

  const pollPaymentStatus = async (sessionId, attempts = 0) => {
    const maxAttempts = 5;
    setCheckingPayment(true);

    if (attempts >= maxAttempts) {
      setCheckingPayment(false);
      toast.info("Payment status check timed out. Please refresh the page.");
      return;
    }

    try {
      const response = await getCheckoutStatus(sessionId);
      
      if (response.data.payment_status === "paid") {
        toast.success("Payment successful! Your subscription is now active.");
        fetchData();
        setCheckingPayment(false);
        // Clear URL params
        window.history.replaceState({}, document.title, window.location.pathname);
        return;
      } else if (response.data.status === "expired") {
        toast.error("Payment session expired. Please try again.");
        setCheckingPayment(false);
        window.history.replaceState({}, document.title, window.location.pathname);
        return;
      }

      // Continue polling
      setTimeout(() => pollPaymentStatus(sessionId, attempts + 1), 2000);
    } catch (error) {
      setCheckingPayment(false);
      toast.error("Error checking payment status");
    }
  };

  const handleSubscribe = async (plan) => {
    setProcessingPlan(plan);
    try {
      const response = await createCheckoutSession(plan);
      window.location.href = response.data.url;
    } catch (error) {
      toast.error("Failed to create checkout session");
      setProcessingPlan(null);
    }
  };

  const planFeatures = {
    basic: [
      "Up to 10 rooms",
      "Booking calendar",
      "Basic reporting",
      "Email support"
    ],
    professional: [
      "Up to 50 rooms",
      "All Basic features",
      "OTA integrations",
      "Invoice generation",
      "Priority support"
    ],
    enterprise: [
      "Unlimited rooms",
      "All Professional features",
      "Custom branding",
      "API access",
      "Dedicated support"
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

      {/* Payment Processing Banner */}
      {checkingPayment && (
        <Card className="bg-primary/5 border-primary/20">
          <CardContent className="p-4 flex items-center gap-3">
            <div className="animate-spin rounded-full h-5 w-5 border-2 border-primary border-t-transparent"></div>
            <p>Verifying your payment...</p>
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
                Subscribe to continue using RentGenius after your trial.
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
                  <span className="text-muted-foreground">Monthly Cost</span>
                  <span className="font-semibold">₹{plans[status.plan].price.toLocaleString('en-IN')}/month</span>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Pricing Plans */}
      <div>
        <h2 className="text-2xl font-bold mb-6">Choose Your Plan</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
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
                  {key === "enterprise" && <Shield className="h-5 w-5" />}
                  {plan.name}
                </CardTitle>
                <div className="mt-4">
                  <span className="text-4xl font-bold">₹{plan.price.toLocaleString('en-IN')}</span>
                  <span className="text-muted-foreground">/month</span>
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
                  disabled={processingPlan === key || status?.plan === key}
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
                    "Subscribe"
                  )}
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>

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
              After your 6-month free trial, you'll need to subscribe to continue using RentGenius. 
              Your data will be preserved.
            </p>
          </div>
          <div>
            <h4 className="font-semibold mb-1">Is there a contract?</h4>
            <p className="text-sm text-muted-foreground">
              No contracts. Cancel anytime with no cancellation fees.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default Subscription;
