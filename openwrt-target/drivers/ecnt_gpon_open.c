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
#include <linux/mutex.h>
#include <linux/interrupt.h>
#include <linux/netdevice.h>
#include <linux/etherdevice.h>

#include "../include/ecnt_pon_ioctl.h"

#define DRV_NAME "ecnt-gpon-open"

/* Verified MMIO offsets from phy_ko.c & xpon_ko.c */
#define PON_PHY_CTRL_REG	0x0234
#define PON_PHY_STATUS_REG	0x0298
#define PON_PHY_TX_CTRL_REG	0x4804
#define PON_PHY_ROGUE_CTRL	0x480c
#define PON_PHY_ROGUE_LEN	0x4810
#define GPON_MAC_GLOBAL_CFG_REG	0x4004
#define GPON_MAC_GEM_CMD_REG	0x4040
#define GPON_MAC_GEM_STS_REG	0x4044
#define GPON_MAC_PLOAM_CTRL_REG	0x4048
#define GPON_MAC_RESET_REG	0x404c
#define GPON_MAC_PLOAM_INT_REG	0x4054
#define GPON_MAC_RESP_TIME_REG	0x40ac
#define GPON_MAC_TX_EN_REG	0x4100
#define GPON_MAC_INT_DELAY_REG	0x4208
#define GPON_MAC_GEM_CFG_REG	0x421c
#define GPON_MAC_TCONT_CFG_REG	0x4260
#define GPON_MAC_SUPERFRAME_REG	0x4300

struct ecnt_gpon_priv {
	void __iomem *xpon_base;	/* 0x1fb64000 */
	void __iomem *phy_base;		/* 0x1faf0000 */
	struct gpio_desc *tx_disable;
	struct net_device *ndev;
	int irq;
	struct mutex lock;
	u32 gpon_state;			/* O1..O7 */
	u32 response_time;
	u32 superframe_cnt;
	u32 o3o4_ploam_ctrl;
	u32 dying_gasp_num;
};

static struct ecnt_gpon_priv *g_priv;

static int ecnt_gpon_set_gem_info(struct ecnt_gpon_priv *priv, u16 gem_id,
				  bool valid, bool enc)
{
	u32 cmd;
	int timeout = 3000;

	if (gem_id & 0xf000)
		return -EINVAL;
	if (!priv->xpon_base)
		return 0;

	cmd = BIT(31) | ((u32)enc << 17) | ((u32)valid << 16) | (gem_id & 0x0fff);
	writel(cmd, priv->xpon_base + GPON_MAC_GEM_CMD_REG);
	while (timeout-- > 0) {
		if ((s32)readl(priv->xpon_base + GPON_MAC_GEM_STS_REG) < 0)
			return 0;
		cpu_relax();
	}
	return -ETIMEDOUT;
}

static long ecnt_pon_generic_ioctl(unsigned int cmd, unsigned long arg)
{
	unsigned int dir = _IOC_DIR(cmd);
	unsigned int size = _IOC_SIZE(cmd);
	u8 buf[256];

	if (size > sizeof(buf))
		return -EINVAL;

	if (dir & _IOC_WRITE) {
		if (size && copy_from_user(buf, (void __user *)arg, size))
			return -EFAULT;
	} else {
		memset(buf, 0, size);
	}

	if (dir & _IOC_READ) {
		if (size && copy_to_user((void __user *)arg, buf, size))
			return -EFAULT;
	}
	return 0;
}

static long ecnt_pon_ioctl_locked(struct file *file, unsigned int cmd, unsigned long arg)
{
	u32 val = 0;

	switch (cmd) {
	case ECNT_PHY_IOR_0x01_4:
		val = g_priv->phy_base ? readl(g_priv->phy_base + PON_PHY_STATUS_REG) : 0;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_PHY_IOR_0x02_4:
		val = g_priv->phy_base ? readl(g_priv->phy_base + PON_PHY_TX_CTRL_REG) : 0;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_PHY_IOW_0x01_4:
		if (copy_from_user(&val, (void __user *)arg, sizeof(val)))
			return -EFAULT;
		if (g_priv->phy_base)
			writel(val, g_priv->phy_base + PON_PHY_CTRL_REG);
		return 0;

	case ECNT_GPON_IOR_0x34_4:
		val = g_priv->xpon_base ? (readl(g_priv->xpon_base + GPON_MAC_RESP_TIME_REG) & 0xffff) : g_priv->response_time;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOW_0x34_2: {
		u16 rt = 0;

		if (copy_from_user(&rt, (void __user *)arg, sizeof(rt)))
			return -EFAULT;
		g_priv->response_time = rt;
		if (g_priv->xpon_base) {
			u32 cur = readl(g_priv->xpon_base + GPON_MAC_RESP_TIME_REG);

			writel((cur & 0xffff0000) | rt, g_priv->xpon_base + GPON_MAC_RESP_TIME_REG);
		}
		return 0;
	}

	case ECNT_GPON_IOW_0x35_1: {
		u8 fine = 0;

		if (copy_from_user(&fine, (void __user *)arg, sizeof(fine)))
			return -EFAULT;
		if (g_priv->xpon_base) {
			u32 cur = readl(g_priv->xpon_base + GPON_MAC_INT_DELAY_REG);

			writel((cur & 0xffff00ff) | ((u32)fine << 8), g_priv->xpon_base + GPON_MAC_INT_DELAY_REG);
		}
		return 0;
	}

	case ECNT_GPON_IOW_0x3B_4:
		if (copy_from_user(&val, (void __user *)arg, sizeof(val)))
			return -EFAULT;
		g_priv->dying_gasp_num = val;
		return 0;

	case ECNT_GPON_IOW_0x12_4:
		if (copy_from_user(&val, (void __user *)arg, sizeof(val)))
			return -EFAULT;
		return ecnt_gpon_set_gem_info(g_priv, val & 0x0fff, !!(val & BIT(16)), !!(val & BIT(17)));

	case ECNT_GPON_IOR_0x35_4:
		val = g_priv->xpon_base ? readl(g_priv->xpon_base + GPON_MAC_SUPERFRAME_REG) : g_priv->superframe_cnt;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOR_0x49_4:
		val = g_priv->xpon_base ? readl(g_priv->xpon_base + GPON_MAC_PLOAM_CTRL_REG) : g_priv->o3o4_ploam_ctrl;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOR_0x3B_4:
		val = g_priv->dying_gasp_num;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOR_0x08_4:
		val = g_priv->xpon_base ? readl(g_priv->xpon_base + GPON_MAC_GLOBAL_CFG_REG) : g_priv->gpon_state;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOR_0x0A_4:
		val = g_priv->xpon_base ? readl(g_priv->xpon_base + GPON_MAC_GEM_CFG_REG) : g_priv->gpon_state;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOR_0x11_4:
		val = g_priv->xpon_base ? readl(g_priv->xpon_base + GPON_MAC_TCONT_CFG_REG) : g_priv->gpon_state;
		return copy_to_user((void __user *)arg, &val, sizeof(val)) ? -EFAULT : 0;

	case ECNT_GPON_IOW_0x04_4:
		if (copy_from_user(&val, (void __user *)arg, sizeof(val)))
			return -EFAULT;
		g_priv->gpon_state = val;
		if (g_priv->xpon_base)
			writel(val >= 5 ? 1 : 0, g_priv->xpon_base + GPON_MAC_TX_EN_REG);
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

	case ECNT_PHY_IOW_0x03_4:
	case ECNT_PHY_IOW_0x04_4:
	case ECNT_PHY_IOR_0x04_4:
	case ECNT_PHY_IOR_0x07_4:
	case ECNT_GPON_IOW_0x23_1:
	case ECNT_GPON_IOW_0x24_1:
	case ECNT_GPON_IOW_0x25_1:
	case ECNT_GPON_IOW_0x35_1:
	case ECNT_GPON_IOW_0x0C_2:
	case ECNT_GPON_IOW_0x11_2:
	case ECNT_GPON_IOW_0x30_2:
	case ECNT_GPON_IOW_0x34_2:
	case ECNT_GPON_IOW_0x46_2:
	case ECNT_GPON_IOW_0x47_2:
	case ECNT_GPON_IOW_0x48_2:
	case ECNT_GPON_IOW_0x01_4:
	case ECNT_GPON_IOW_0x02_4:
	case ECNT_GPON_IOW_0x03_4:
	case ECNT_GPON_IOW_0x05_4:
	case ECNT_GPON_IOW_0x06_4:
	case ECNT_GPON_IOW_0x07_4:
	case ECNT_GPON_IOW_0x13_4:
	case ECNT_GPON_IOW_0x15_4:
	case ECNT_GPON_IOW_0x16_4:
	case ECNT_GPON_IOW_0x20_4:
	case ECNT_GPON_IOW_0x33_4:
	case ECNT_GPON_IOW_0x36_4:
	case ECNT_GPON_IOW_0x37_4:
	case ECNT_GPON_IOW_0x38_4:
	case ECNT_GPON_IOW_0x39_4:
	case ECNT_GPON_IOW_0x3A_4:
	case ECNT_GPON_IOW_0x3C_4:
	case ECNT_GPON_IOW_0x3D_4:
	case ECNT_GPON_IOW_0x3E_4:
	case ECNT_GPON_IOW_0x3F_4:
	case ECNT_GPON_IOW_0x40_4:
	case ECNT_GPON_IOW_0x41_4:
	case ECNT_GPON_IOW_0x42_4:
	case ECNT_GPON_IOW_0x43_4:
	case ECNT_GPON_IOW_0x44_4:
	case ECNT_GPON_IOW_0x45_4:
	case ECNT_GPON_IOW_0x49_4:
	case ECNT_GPON_IOW_0x4B_4:
	case ECNT_GPON_IOW_0x4C_4:
	case ECNT_GPON_IOW_0x4D_4:
	case ECNT_GPON_IOW_0x4E_4:
	case ECNT_GPON_IOW_0x50_4:
	case ECNT_GPON_IOW_0x53_4:
	case ECNT_GPON_IOW_0x57_4:
	case ECNT_GPON_IOW_0x5A_4:
	case ECNT_GPON_IOW_0x60_4:
	case ECNT_GPON_IOW_0x62_4:
	case ECNT_GPON_IOW_0x64_4:
	case ECNT_GPON_IOW_0x65_4:
	case ECNT_GPON_IOW_0x66_4:
	case ECNT_GPON_IOW_0x67_4:
	case ECNT_GPON_IOW_0x6A_4:
	case ECNT_GPON_IOW_0x6B_4:
	case ECNT_GPON_IOR_0x09_4:
	case ECNT_GPON_IOR_0x0B_4:
	case ECNT_GPON_IOR_0x0D_4:
	case ECNT_GPON_IOR_0x10_4:
	case ECNT_GPON_IOR_0x14_4:
	case ECNT_GPON_IOR_0x15_4:
	case ECNT_GPON_IOR_0x17_4:
	case ECNT_GPON_IOR_0x20_4:
	case ECNT_GPON_IOR_0x21_4:
	case ECNT_GPON_IOR_0x23_4:
	case ECNT_GPON_IOR_0x30_4:
	case ECNT_GPON_IOR_0x31_4:
	case ECNT_GPON_IOR_0x32_4:
	case ECNT_GPON_IOR_0x33_4:
	case ECNT_GPON_IOR_0x36_4:
	case ECNT_GPON_IOR_0x39_4:
	case ECNT_GPON_IOR_0x3A_4:
	case ECNT_GPON_IOR_0x3C_4:
	case ECNT_GPON_IOR_0x3D_4:
	case ECNT_GPON_IOR_0x3E_4:
	case ECNT_GPON_IOR_0x3F_4:
	case ECNT_GPON_IOR_0x40_4:
	case ECNT_GPON_IOR_0x41_4:
	case ECNT_GPON_IOR_0x45_4:
	case ECNT_GPON_IOR_0x4A_4:
	case ECNT_GPON_IOR_0x54_4:
	case ECNT_GPON_IOR_0x55_4:
	case ECNT_GPON_IOR_0x61_4:
	case ECNT_GPON_IOR_0x63_4:
	case ECNT_GPON_IOR_0x6A_4:
	case ECNT_GPON_IOR_0x6C_4:
	case ECNT_GPON_IOR_0x6D_4:
	case ECNT_IF_IOW_0x2B_1:
	case ECNT_IF_IOW_0x50_2:
	case ECNT_IF_IOW_0x01_4:
	case ECNT_IF_IOW_0x03_4:
	case ECNT_IF_IOW_0x05_4:
	case ECNT_IF_IOW_0x06_4:
	case ECNT_IF_IOW_0x08_4:
	case ECNT_IF_IOW_0x0A_4:
	case ECNT_IF_IOW_0x0B_4:
	case ECNT_IF_IOW_0x0C_4:
	case ECNT_IF_IOW_0x20_4:
	case ECNT_IF_IOW_0x21_4:
	case ECNT_IF_IOW_0x24_4:
	case ECNT_IF_IOW_0x25_4:
	case ECNT_IF_IOW_0x29_4:
	case ECNT_IF_IOW_0x42_4:
	case ECNT_IF_IOW_0x43_4:
	case ECNT_IF_IOW_0x45_4:
	case ECNT_IF_IOW_0x47_4:
	case ECNT_IF_IOW_0x4A_4:
	case ECNT_IF_IOW_0x4B_4:
	case ECNT_IF_IOW_0x81_4:
	case ECNT_IF_IOW_0x83_4:
	case ECNT_IF_IOW_0x84_4:
	case ECNT_FDET_IOW_0x03_4:
	case ECNT_FDET_IOR_0x01_4:
	case ECNT_FDET_IOR_0x02_4:
	case ECNT_FDET_IOR_0x03_4:
		return ecnt_pon_generic_ioctl(cmd, arg);

	default:
		return -ENOTTY;
	}
}

static long ecnt_pon_ioctl(struct file *file, unsigned int cmd, unsigned long arg)
{
	long ret;

	if (!g_priv)
		return -ENODEV;

	mutex_lock(&g_priv->lock);
	ret = ecnt_pon_ioctl_locked(file, cmd, arg);
	mutex_unlock(&g_priv->lock);
	return ret;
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

static irqreturn_t ecnt_xpon_irq(int irq, void *dev_id)
{
	struct ecnt_gpon_priv *priv = dev_id;
	u32 status;

	if (!priv || !priv->xpon_base)
		return IRQ_NONE;

	status = readl(priv->xpon_base + GPON_MAC_PLOAM_INT_REG);
	if (!status)
		return IRQ_NONE;

	writel(status, priv->xpon_base + GPON_MAC_PLOAM_INT_REG);
	return IRQ_HANDLED;
}

static netdev_tx_t ecnt_pon_xmit(struct sk_buff *skb, struct net_device *ndev)
{
	dev_kfree_skb(skb);
	ndev->stats.tx_dropped++;
	return NETDEV_TX_OK;
}

static const struct net_device_ops ecnt_pon_netdev_ops = {
	.ndo_start_xmit = ecnt_pon_xmit,
};

static int ecnt_gpon_probe(struct platform_device *pdev)
{
	struct ecnt_gpon_priv *priv;
	int ret;

	priv = devm_kzalloc(&pdev->dev, sizeof(*priv), GFP_KERNEL);
	if (!priv)
		return -ENOMEM;

	mutex_init(&priv->lock);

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

	priv->irq = platform_get_irq_optional(pdev, 0);
	if (priv->irq > 0) {
		ret = devm_request_irq(&pdev->dev, priv->irq, ecnt_xpon_irq,
				       0, DRV_NAME, priv);
		if (ret)
			return ret;
	}

	priv->ndev = alloc_etherdev(0);
	if (priv->ndev) {
		strscpy(priv->ndev->name, "pon%d", IFNAMSIZ);
		priv->ndev->netdev_ops = &ecnt_pon_netdev_ops;
		SET_NETDEV_DEV(priv->ndev, &pdev->dev);
		if (register_netdev(priv->ndev)) {
			free_netdev(priv->ndev);
			priv->ndev = NULL;
		}
	}

	g_priv = priv;
	platform_set_drvdata(pdev, priv);

	ret = misc_register(&ecnt_pon_misc);
	if (ret) {
		if (priv->ndev) {
			unregister_netdev(priv->ndev);
			free_netdev(priv->ndev);
		}
		return ret;
	}

	dev_info(&pdev->dev, "EcoNet EN7523 open-source GPON /dev/pon registered\n");
	return 0;
}

static void ecnt_gpon_remove(struct platform_device *pdev)
{
	struct ecnt_gpon_priv *priv = platform_get_drvdata(pdev);

	misc_deregister(&ecnt_pon_misc);
	if (priv && priv->ndev) {
		unregister_netdev(priv->ndev);
		free_netdev(priv->ndev);
	}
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
