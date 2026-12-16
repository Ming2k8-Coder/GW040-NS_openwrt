// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * Open-source GPON / xPON MAC & MT7570 BOSA driver for EcoNet/Airoha EN7523
 * Reconstructed from reverse-engineered register map (xpon.ko / phy.ko / sif.ko)
 */

#include <linux/module.h>
#include <linux/platform_device.h>
#include <linux/miscdevice.h>
#include <linux/fs.h>
#include <linux/io.h>
#include <linux/uaccess.h>
#include <linux/gpio/consumer.h>

#include "../include/ecnt_pon_ioctl.h"

#define DRV_NAME "ecnt-gpon-open"

/* Verified MMIO offsets from phy_ko.c & xpon_ko.c */
#define PON_PHY_CTRL_REG	0x0234
#define PON_PHY_STATUS_REG	0x0298
#define PON_PHY_ROGUE_CTRL	0x480c
#define PON_PHY_ROGUE_LEN	0x4810
#define GPON_MAC_GLOBAL_CFG_REG	0x4004

struct ecnt_gpon_priv {
	void __iomem *xpon_base;	/* 0x1fb64000 */
	void __iomem *phy_base;		/* 0x1faf0000 */
	struct gpio_desc *tx_disable;
	u32 gpon_state;			/* O1..O7 */
	u32 response_time;
	u32 superframe_cnt;
	u32 o3o4_ploam_ctrl;
	u32 dying_gasp_num;
};

static struct ecnt_gpon_priv *g_priv;

static long ecnt_pon_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
	u32 val = 0;

	if (!g_priv)
		return -ENODEV;

	switch (cmd) {
	case ECNT_PHY_IOR_0x01_4:
		val = g_priv->phy_base ? readl(g_priv->phy_base + PON_PHY_STATUS_REG) : 0;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOR_0x34_4:
		val = g_priv->response_time;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOR_0x35_4:
		val = g_priv->superframe_cnt;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOR_0x49_4:
		val = g_priv->o3o4_ploam_ctrl;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOR_0x3B_4:
		val = g_priv->dying_gasp_num;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOR_0x08_4:
		val = g_priv->xpon_base ? readl(g_priv->xpon_base + GPON_MAC_GLOBAL_CFG_REG) : g_priv->gpon_state;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOR_0x0A_4:
	case ECNT_GPON_IOR_0x11_4:
		val = g_priv->gpon_state;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOW_0x04_4:
		if (copy_from_user(&val, (void __user *)arg, sizeof(val)))
			return -EFAULT;
		g_priv->gpon_state = val;
		return 0;

	case ECNT_GPON_IOW_0x52_4:
		if (copy_from_user(&val, (void __user *)arg, sizeof(val)))
			return -EFAULT;
		g_priv->dying_gasp_num += val;
		return 0;

	case ECNT_IF_IOW_0x4F_4:
		if (copy_from_user(&val, (void __user *)arg, sizeof(val)))
			return -EFAULT;
		if (g_priv->tx_disable && val)
			gpiod_set_value_cansleep(g_priv->tx_disable, 0);
		return 0;

	default:
		return -ENOTTY;
	}
}

static const struct file_operations ecnt_pon_fops = {
	.owner		= THIS_MODULE,
	.unlocked_ioctl	= ecnt_pon_ioctl,
};

static struct miscdevice ecnt_pon_misc = {
	.minor	= MISC_DYNAMIC_MINOR,
	.name	= "pon",
	.fops	= &ecnt_pon_fops,
};

static int ecnt_gpon_probe(struct platform_device *pdev)
{
	struct ecnt_gpon_priv *priv;
	int ret;

	priv = devm_kzalloc(&pdev->dev, sizeof(*priv), GFP_KERNEL);
	if (!priv)
		return -ENOMEM;

	priv->xpon_base = devm_platform_ioremap_resource(pdev, 0);
	if (IS_ERR(priv->xpon_base))
		return PTR_ERR(priv->xpon_base);

	if (platform_get_resource(pdev, IORESOURCE_MEM, 1)) {
		priv->phy_base = devm_platform_ioremap_resource(pdev, 1);
		if (IS_ERR(priv->phy_base))
			return PTR_ERR(priv->phy_base);
	}

	priv->tx_disable = devm_gpiod_get_optional(&pdev->dev, "tx-disable", GPIOD_OUT_HIGH);
	if (IS_ERR(priv->tx_disable))
		return PTR_ERR(priv->tx_disable);

	g_priv = priv;
	platform_set_drvdata(pdev, priv);

	ret = misc_register(&ecnt_pon_misc);
	if (ret)
		return ret;

	dev_info(&pdev->dev, "EcoNet EN7523 open-source GPON /dev/pon registered\n");
	return 0;
}

static void ecnt_gpon_remove(struct platform_device *pdev)
{
	misc_deregister(&ecnt_pon_misc);
	g_priv = NULL;
}

static const struct of_device_id ecnt_gpon_of_match[] = {
	{ .compatible = "econet,ecnt-xpon" },
	{ /* sentinel */ }
};
MODULE_DEVICE_TABLE(of, ecnt_gpon_of_match);

static struct platform_driver ecnt_gpon_driver = {
	.probe	= ecnt_gpon_probe,
	.remove	= ecnt_gpon_remove,
	.driver	= {
		.name		= DRV_NAME,
		.of_match_table	= ecnt_gpon_of_match,
	},
};
module_platform_driver(ecnt_gpon_driver);

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Open-source EcoNet EN7523 GPON /dev/pon driver");
