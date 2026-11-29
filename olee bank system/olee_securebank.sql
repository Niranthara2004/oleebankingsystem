-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Aug 28, 2026 at 07:15 PM
-- Server version: 10.4.32-MariaDB
-- PHP Version: 8.1.25

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `olee_securebank`
--

-- --------------------------------------------------------

--
-- Table structure for table `accounts`
--

CREATE TABLE `accounts` (
  `id` int(11) NOT NULL,
  `user_id` int(11) NOT NULL,
  `account_number` varchar(20) NOT NULL,
  `account_type` varchar(30) NOT NULL,
  `balance` decimal(15,2) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL
) ;

--
-- Dumping data for table `accounts`
--

INSERT INTO `accounts` (`id`, `user_id`, `account_number`, `account_type`, `balance`, `is_active`, `created_at`) VALUES
(1, 6, 'DEMOC1CURR01', 'current', 1140.00, 1, '2026-08-28 10:48:13'),
(2, 6, 'DEMOC1SAVE01', 'savings', 350.00, 1, '2026-08-28 10:48:13'),
(3, 7, 'DEMOC2CURR01', 'current', 375.00, 1, '2026-08-28 10:48:13'),
(4, 7, 'DEMOBILL001', 'current', 260.00, 1, '2026-08-28 10:48:13');

-- --------------------------------------------------------

--
-- Table structure for table `security_logs`
--

CREATE TABLE `security_logs` (
  `id` int(11) NOT NULL,
  `user_id` int(11) DEFAULT NULL,
  `event_type` varchar(100) NOT NULL,
  `severity` varchar(20) NOT NULL,
  `ip_address` varchar(45) DEFAULT NULL,
  `details` text DEFAULT NULL,
  `created_at` datetime NOT NULL
) ;

--
-- Dumping data for table `security_logs`
--

INSERT INTO `security_logs` (`id`, `user_id`, `event_type`, `severity`, `ip_address`, `details`, `created_at`) VALUES
(1, 3, 'auth.register', 'info', '127.0.0.1', 'testcustomer@example.com', '2026-08-28 08:23:34'),
(2, 3, 'auth.login_success', 'info', '127.0.0.1', 'testcustomer@example.com', '2026-08-28 08:24:01'),
(3, 3, 'auth.logout', 'info', '127.0.0.1', '/auth/logout', '2026-08-28 08:25:45'),
(4, 3, 'auth.login_failed', 'warning', '127.0.0.1', 'testcustomer@example.com', '2026-08-28 08:26:09'),
(5, 4, 'auth.login_failed', 'warning', '127.0.0.1', 'admin@oleesecurebank.local', '2026-08-28 08:33:46'),
(6, 4, 'auth.login_success', 'info', '127.0.0.1', 'admin@oleesecurebank.local', '2026-08-28 08:34:34'),
(7, 4, 'access.denied', 'warning', '127.0.0.1', '/customer/dashboard', '2026-08-28 08:35:35'),
(8, 4, 'auth.logout', 'info', '127.0.0.1', '/auth/logout', '2026-08-28 08:37:14'),
(9, 1, 'auth.login_success', 'info', '127.0.0.1', 'dumi@gmail.com', '2026-08-28 08:37:38'),
(10, 1, 'access.denied', 'warning', '127.0.0.1', '/admin/dashboard', '2026-08-28 08:37:44'),
(11, 1, 'access.denied', 'warning', '127.0.0.1', '/admin/dashboard', '2026-08-28 08:39:23'),
(12, 1, 'ids.forbidden_access_threshold', 'warning', '127.0.0.1', 'Repeated unauthorized access (HTTP 403) exceeded 3 in 10 minutes.', '2026-08-28 08:39:25'),
(13, 1, 'access.denied', 'warning', '127.0.0.1', '/admin/dashboard', '2026-08-28 08:39:25'),
(14, 1, 'access.denied', 'warning', '127.0.0.1', '/admin/dashboard', '2026-08-28 08:39:35'),
(15, 1, 'access.denied', 'warning', '127.0.0.1', '/admin/dashboard', '2026-08-28 08:41:10'),
(16, 1, 'banking.transfer_rejected', 'warning', '127.0.0.1', 'invalid_input path=/customer/transfers', '2026-08-28 08:41:30'),
(17, 1, 'access.denied', 'warning', '127.0.0.1', '/admin/dashboard', '2026-08-28 08:41:57'),
(18, 1, 'auth.logout', 'info', '127.0.0.1', '/auth/logout', '2026-08-28 08:43:03'),
(19, 4, 'auth.login_success', 'info', '127.0.0.1', 'admin@oleesecurebank.local', '2026-08-28 08:43:43'),
(20, 4, 'access.denied', 'warning', '127.0.0.1', '/customer/dashboard', '2026-08-28 08:43:45'),
(21, 4, 'ids.forbidden_access_threshold', 'warning', '127.0.0.1', 'Repeated unauthorized access (HTTP 403) exceeded 3 in 10 minutes.', '2026-08-28 08:44:03'),
(22, 4, 'access.denied', 'warning', '127.0.0.1', '/customer/dashboard', '2026-08-28 08:44:03'),
(23, 4, 'auth.logout', 'info', '127.0.0.1', '/auth/logout', '2026-08-28 08:50:07'),
(24, 1, 'auth.login_success', 'info', '127.0.0.1', 'dumi@gmail.com', '2026-08-28 08:50:33'),
(25, 1, 'ids.forbidden_access_threshold', 'warning', '127.0.0.1', 'Repeated unauthorized access (HTTP 403) exceeded 3 in 10 minutes.', '2026-08-28 08:50:35'),
(26, 1, 'access.denied', 'warning', '127.0.0.1', '/admin/dashboard', '2026-08-28 08:50:35'),
(27, 5, 'auth.register', 'info', '127.0.0.1', 'stage8.e2e.20260828@example.test', '2026-08-28 10:33:51'),
(28, 5, 'auth.login_success', 'info', '127.0.0.1', 'stage8.e2e.20260828@example.test', '2026-08-28 10:33:52'),
(29, 5, 'banking.transfer_rejected', 'warning', '127.0.0.1', 'invalid_input path=/api/customer/transfers', '2026-08-28 10:33:52'),
(30, 5, 'banking.transfer_rejected', 'warning', '127.0.0.1', 'expired_form_token path=/api/customer/transfers', '2026-08-28 10:33:52'),
(31, 5, 'access.denied', 'warning', '127.0.0.1', '/api/admin/dashboard', '2026-08-28 10:33:52'),
(32, 5, 'access.denied', 'warning', '127.0.0.1', '/api/admin/customers', '2026-08-28 10:33:52'),
(33, 5, 'ids.forbidden_access_threshold', 'warning', '127.0.0.1', 'Repeated unauthorized access (HTTP 403) exceeded 3 in 10 minutes.', '2026-08-28 10:33:52'),
(34, 5, 'access.denied', 'warning', '127.0.0.1', '/api/admin/activity', '2026-08-28 10:33:52'),
(35, 5, 'ids.suspicious_input', 'warning', '127.0.0.1', 'Suspicious input pattern detected on path /.', '2026-08-28 10:33:52'),
(36, 5, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 10:33:52'),
(37, 5, 'auth.login_failed', 'warning', '127.0.0.1', 'stage8.e2e.20260828@example.test', '2026-08-28 10:33:52'),
(38, 5, 'auth.login_failed', 'warning', '127.0.0.1', 'stage8.e2e.20260828@example.test', '2026-08-28 10:33:52'),
(39, 5, 'auth.login_failed', 'warning', '127.0.0.1', 'stage8.e2e.20260828@example.test', '2026-08-28 10:33:52'),
(40, 5, 'auth.login_failed', 'warning', '127.0.0.1', 'stage8.e2e.20260828@example.test', '2026-08-28 10:33:52'),
(41, NULL, 'ids.failed_login_threshold', 'warning', '127.0.0.1', 'Failed login warning threshold (5) in 10 minutes for stage8.e2e.20260828@example.test.', '2026-08-28 10:33:52'),
(42, 5, 'auth.login_failed', 'warning', '127.0.0.1', 'stage8.e2e.20260828@example.test', '2026-08-28 10:33:52'),
(43, 5, 'auth.login_success', 'info', '127.0.0.1', 'stage8.e2e.20260828@example.test', '2026-08-28 10:33:52'),
(44, 5, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 10:33:52'),
(45, NULL, 'auth.login_failed', 'warning', '127.0.0.1', 'nobody@example.test', '2026-08-28 10:34:56'),
(46, 6, 'auth.login_success', 'info', '127.0.0.1', 'demo.customer1@example.local', '2026-08-28 10:57:24'),
(47, 6, 'banking.transfer_success', 'info', '127.0.0.1', 'reference=469457f7-a537-46ec-b7b1-44e1d0b1d488 amount=100.00 sender=DEMOC1CURR01 receiver=DEMOC2CURR01 path=/api/customer/transfers', '2026-08-28 10:57:24'),
(48, 6, 'banking.transfer_success', 'info', '127.0.0.1', 'reference=dfd1b127-d6a8-471c-a499-c23fec13b558 amount=25.00 sender=DEMOC1CURR01 receiver=DEMOC2CURR01 path=/api/customer/transfers', '2026-08-28 10:57:24'),
(49, 6, 'banking.transfer_rejected', 'warning', '127.0.0.1', 'expired_form_token path=/api/customer/transfers', '2026-08-28 10:57:24'),
(50, 6, 'banking.bill_success', 'info', '127.0.0.1', 'reference=e1adf826-3f01-4605-945c-7b5af822ff0e amount=10.00 sender=DEMOC1CURR01 receiver=DEMOBILL001 path=/api/customer/bills', '2026-08-28 10:57:24'),
(51, 6, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 10:57:24'),
(52, 7, 'auth.login_success', 'info', '127.0.0.1', 'demo.customer2@example.local', '2026-08-28 10:57:25'),
(53, 7, 'banking.transfer_rejected', 'warning', '127.0.0.1', 'invalid_input path=/api/customer/transfers', '2026-08-28 10:57:25'),
(54, 7, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 10:57:25'),
(55, 6, 'auth.login_success', 'info', '127.0.0.1', 'demo.customer1@example.local', '2026-08-28 11:06:31'),
(56, 6, 'access.denied', 'warning', '127.0.0.1', '/api/admin/dashboard', '2026-08-28 11:06:31'),
(57, 6, 'access.denied', 'warning', '127.0.0.1', '/api/admin/customers', '2026-08-28 11:06:31'),
(58, 6, 'ids.forbidden_access_threshold', 'warning', '127.0.0.1', 'Repeated unauthorized access (HTTP 403) exceeded 3 in 10 minutes.', '2026-08-28 11:06:31'),
(59, 6, 'access.denied', 'warning', '127.0.0.1', '/api/admin/activity', '2026-08-28 11:06:31'),
(60, 6, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 11:06:31'),
(61, 4, 'auth.login_success', 'info', '127.0.0.1', 'admin@oleesecurebank.local', '2026-08-28 11:13:13'),
(62, 4, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 11:14:50'),
(63, 1, 'auth.login_failed', 'warning', '127.0.0.1', 'dumi@gmail.com', '2026-08-28 11:15:05'),
(64, 1, 'auth.login_success', 'info', '127.0.0.1', 'dumi@gmail.com', '2026-08-28 11:15:13'),
(65, 1, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 11:17:03'),
(66, 1, 'auth.login_success', 'info', '127.0.0.1', 'dumi@gmail.com', '2026-08-28 11:23:40'),
(67, 1, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 11:24:04'),
(68, 4, 'auth.login_success', 'info', '127.0.0.1', 'admin@oleesecurebank.local', '2026-08-28 11:24:34'),
(69, 1, 'auth.login_failed', 'warning', '127.0.0.1', 'dumi@gmail.com', '2026-08-28 11:57:29'),
(70, 1, 'auth.login_failed', 'warning', '127.0.0.1', 'dumi@gmail.com', '2026-08-28 11:57:38'),
(71, 1, 'auth.login_success', 'info', '127.0.0.1', 'dumi@gmail.com', '2026-08-28 11:58:23'),
(72, 6, 'auth.login_success', 'info', '127.0.0.1', 'demo.customer1@example.local', '2026-08-28 12:06:50'),
(73, 6, 'auth.login_success', 'info', '127.0.0.1', 'demo.customer1@example.local', '2026-08-28 12:13:16'),
(74, 1, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 12:33:50'),
(75, 6, 'auth.login_success', 'info', '127.0.0.1', 'demo.customer1@example.local', '2026-08-28 12:34:09'),
(76, 6, 'banking.transfer_rejected', 'warning', '127.0.0.1', 'invalid_input path=/api/customer/transfers', '2026-08-28 12:39:13'),
(77, 6, 'banking.transfer_success', 'info', '127.0.0.1', 'reference=74d0aff6-3cd5-4661-854a-ba91c179642b amount=250.00 sender=DEMOC1CURR01 receiver=DEMOBILL001 path=/api/customer/transfers', '2026-08-28 12:40:08'),
(78, 6, 'banking.transfer_rejected', 'warning', '127.0.0.1', 'invalid_input path=/api/customer/transfers', '2026-08-28 12:41:02'),
(79, 6, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 12:43:06'),
(80, 8, 'auth.register', 'info', '127.0.0.1', 'amidu@gmail.com', '2026-08-28 12:48:33'),
(81, 8, 'auth.login_success', 'info', '127.0.0.1', 'amidu@gmail.com', '2026-08-28 12:49:20'),
(82, 4, 'auth.login_failed', 'warning', '127.0.0.1', 'admin@oleesecurebank.local', '2026-08-28 14:13:10'),
(83, 4, 'auth.login_failed', 'warning', '127.0.0.1', 'admin@oleesecurebank.local', '2026-08-28 14:15:40'),
(84, 4, 'auth.login_success', 'info', '127.0.0.1', 'admin@oleesecurebank.local', '2026-08-28 14:16:54'),
(85, 4, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 14:28:26'),
(86, 6, 'auth.login_failed', 'warning', '127.0.0.1', 'demo.customer1@example.local', '2026-08-28 14:28:39'),
(87, 6, 'auth.login_failed', 'warning', '127.0.0.1', 'demo.customer1@example.local', '2026-08-28 14:28:45'),
(88, 9, 'auth.register', 'info', '127.0.0.1', 'chsnux@gmail.com', '2026-08-28 15:45:05'),
(89, 9, 'auth.login_failed', 'warning', '127.0.0.1', 'chsnux@gmail.com', '2026-08-28 15:45:31'),
(90, 9, 'auth.login_success', 'info', '127.0.0.1', 'chsnux@gmail.com', '2026-08-28 15:45:44'),
(91, 9, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 15:45:52'),
(92, 7, 'auth.login_success', 'info', '127.0.0.1', 'demo.customer2@example.local', '2026-08-28 15:47:23'),
(93, 7, 'banking.transfer_rejected', 'warning', '127.0.0.1', 'invalid_input path=/api/customer/transfers', '2026-08-28 15:49:44'),
(94, 7, 'banking.transfer_success', 'info', '127.0.0.1', 'reference=9e295a19-0225-4636-8a0b-c165b9d75e1b amount=25.00 sender=DEMOBILL001 receiver=DEMOC1CURR01 path=/api/customer/transfers', '2026-08-28 15:49:58'),
(95, 7, 'banking.transfer_rejected', 'warning', '127.0.0.1', 'invalid_input path=/api/customer/transfers', '2026-08-28 15:50:25'),
(96, 7, 'access.denied', 'warning', '127.0.0.1', '/api/admin/dashboard', '2026-08-28 15:51:53'),
(97, 7, 'access.denied', 'warning', '127.0.0.1', '/api/admin/dashboard', '2026-08-28 15:51:59'),
(98, 6, 'auth.login_success', 'info', '127.0.0.1', 'demo.customer1@example.local', '2026-08-28 15:52:27'),
(99, 6, 'auth.logout', 'info', '127.0.0.1', '/api/auth/logout', '2026-08-28 15:52:59');

-- --------------------------------------------------------

--
-- Table structure for table `transactions`
--

CREATE TABLE `transactions` (
  `id` int(11) NOT NULL,
  `reference` varchar(36) NOT NULL,
  `sender_account_id` int(11) NOT NULL,
  `receiver_account_id` int(11) NOT NULL,
  `amount` decimal(15,2) NOT NULL,
  `description` varchar(255) DEFAULT NULL,
  `status` varchar(20) NOT NULL,
  `created_at` datetime NOT NULL,
  `signature` longblob DEFAULT NULL
) ;

--
-- Dumping data for table `transactions`
--

INSERT INTO `transactions` (`id`, `reference`, `sender_account_id`, `receiver_account_id`, `amount`, `description`, `status`, `created_at`, `signature`) VALUES
(1, '469457f7-a537-46ec-b7b1-44e1d0b1d488', 1, 3, 100.00, 'v1.NBBH8nnNp8gA3BLm.ppFwEFko0gtzhv1t9hSg5I8dukMOyl5gPe/9D8VAaPI5xaOHlg==', 'completed', '2026-08-28 10:57:24', 0x36ff2b3fd982961295ca611f1e6d4e464aaa1b0c0261b402a43c24e9f31ee40141d724525f2ccf43f0e139c530476331051ed2397c6361796fb43278ee766ba61d7990c62d154542257438de517a588626c40a4b6b6881ffc9495e221d89c25325c7faf2cb1dcf925f97d97cc1fb7dd757045903431bfa704a017d84b8c416c2362f55eb91f157ab6dcecd161d9c1c4c580caec33dbb205dbed02dc59671c19f5e3b73c934290ae7907677093cc89a87fcfac5aa79c0b4981ec6c72340c1b8a458f931490953a04923a94e588c49d05cff98f8ed0cab88e8c28e1fa321ed0f30c6615edd5f82820d53edf41a76efb0bbb59d14f842dde1f80ffcb2f7e1fbf732),
(2, 'dfd1b127-d6a8-471c-a499-c23fec13b558', 1, 3, 25.00, 'v1.M4OBJXMstTAxM/at.+sGDfcGCxYBRTLMkr4mN3cCXu89SayDk5u0hBU2Vphvzz5TJ', 'completed', '2026-08-28 10:57:24', 0x30becdebc3d2a7fc244863fc4b7c42ac81c49e002c5c8c0d07730c662840c59b648fc5a7635bbdc24f9f7f1c0a46473cd0b7bc87ee24050209dff683d21c9b73c514d2110a524708804508779e39f8769bedf3b1eba306266ebd533fe5b07ac47ec45cc8e738d8a2aa06759986a1af745e440172972bd238907510bed1b9dfcac95b66335524384927ce0222a6fbc047be6c901bf6296864d57fac627e9a625bbcdfe0b5d89935e75ef04a170329b445a9a69834c77698a02486fca53ac043b7a40a65c5aee8169dc35d4a93380d5f29ca7d19da001346d1b569d5e06f0c424c879aa7e414c2b3030aad871e38988c7aade0c02d6865ed6d6e48d7c488a5b8dd),
(3, 'e1adf826-3f01-4605-945c-7b5af822ff0e', 1, 4, 10.00, 'v1.9wO/bSUxxJRX3GJV.4vC9jpsgg8KLZ4KDJDoRjyYiOlcWQ5QIjqikQV6mwCGQ2EA5VX5DzY7w', 'completed', '2026-08-28 10:57:24', 0x40149e8ad10eb229e146d7ef0b4f066fd56d273910158a54ee26d696520a6c2006d22237e1b874a3eb7ac1b11a6d49926ddeca108c43cf9c24a438ca26208a5999aa8a640c7cf1394f4902acbaa364843f58ee7dd5f07e18c326d1d7425318432f5744cac225d5465e4fecc0406616cab36c34f6104727bc7035243f4c159f7d6d4fab0429bb3d6c85198908ccb1abfb28de1d7f2ad0739349ea462de9b7a46a838337d31a3854a312d646c1fadbeec4a28efdd27c44e519fb5c38be46bd73220c791fa15ff20ccd52d6e8f242926662c9e2f3d20d1c6fcfc7c3f7fe2e1636e34f42fb4c1cbde6d0d43bd0b6cbbae2a2e661cb3c7b6e81ab0eb9fc7ebfab625f),
(4, '74d0aff6-3cd5-4661-854a-ba91c179642b', 1, 4, 250.00, 'v1.N+PQRKwZHPgcJKFr.IpPqwkt25PT8XLrZ2XLm6f7LbSo=', 'completed', '2026-08-28 12:40:08', 0x766508d4660d77214a9dd537cadb841f2ff17f52993e03b65c8eba0c243da1fe1ed8901d01aa7d797ffa69fdb52a6c735c5ca31d5efab5c6d21c3a62dfc95274443ac60f2969a96cab652d40d2228c53fd54c95c010f2c328d10c5aab31fd48e5184de7eae8c222e9c13394def671e8b053d39665fb1033f95fdd9bcfc0e6b15a4a572c7a032bdf93c159925cc243415c7008dfa4e57eb745bf96f03b926c2422f25c0b3b4e86306aa2d961080a817a24aabccde8b0a667051242a0803408f924716b3a3c6aea49ef60bc56e22eca0a22003ade4a9f4047f4cea5e234ba63660260d790719fca20a7188153984193b98a7e840f86d71aef4103b076c5c157d3f),
(5, '9e295a19-0225-4636-8a0b-c165b9d75e1b', 4, 1, 25.00, 'v1.njH8nuivRqCunVvr.mw05zyfLgFcgFwc5s3RkBhXLcac=', 'completed', '2026-08-28 15:49:58', 0x0e004d33137697e83c6dccf3cb6663f69c587f289cd4030400e1074bfe466720390a6649fe812442c550f4f9dce5e1607fcd771fb8c95089488c9af04d1703120bbf1f8f2a2b31ebd11dfc59c43ab038c6dcc28a0f1331b4481b4b96124d7daaa4ba53522686655bf43f2631d440adb0e598e0d9edee99f60aecaf6bb93b04475cc1da63e7ead08b347c82836312b845d27ab6f09a785b45eeca517bec64a067bab8bfe3ad0c80fc6f25e6f7f2308aca3c234b1f56a3e17e4d130eb0b51e480316b07fd9d15b7e3681aaa24a7c509456bdbf3c2a79440408cb9e47b15aa15154cda89640a1144a6ed2b21345d36cd9ba463ff5b82a410bc23a97000cc988d5fb);

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

CREATE TABLE `users` (
  `id` int(11) NOT NULL,
  `full_name` varchar(120) NOT NULL,
  `email` varchar(255) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `role` varchar(20) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `created_at` datetime NOT NULL,
  `updated_at` datetime NOT NULL
) ;

--
-- Dumping data for table `users`
--

INSERT INTO `users` (`id`, `full_name`, `email`, `password_hash`, `role`, `is_active`, `created_at`, `updated_at`) VALUES
(1, 'dumidu', 'dumi@gmail.com', '$argon2id$v=19$m=19456,t=2,p=1$nLDV9S6miG+O+ynnJzwoOA$aW1/UQGruO6JL5FkNhXwQD5IoAdKP4Y4m70dOOEbeJg', 'customer', 1, '2026-08-27 21:31:56', '2026-08-27 21:31:56'),
(3, 'Test Customer', 'testcustomer@example.com', '$argon2id$v=19$m=19456,t=2,p=1$pashiyYBYnJ3j0mKoQXrcA$kmT1mrm0VC9ScWdmMMJfaATXGK9mB6WTuG/16wLh5Ps', 'customer', 1, '2026-08-28 08:23:34', '2026-08-28 08:23:34'),
(4, 'Demo Administrator', 'admin@oleesecurebank.local', '$argon2id$v=19$m=65536,t=3,p=4$5TdKvVOdrIl0dIWRCAElVg$WXaQOLXnlNkH102YNrMsa0InoYUpbMtXONqBPEoKj/E', 'administrator', 1, '0000-00-00 00:00:00', '0000-00-00 00:00:00'),
(5, 'Stage Eight Customer', 'stage8.e2e.20260828@example.test', '$argon2id$v=19$m=19456,t=2,p=1$iQ/J4Ja4XFH7CHDBEg3Spw$TULBAs3Okeyq2x1hEJZJx2EeFOWTU7GbvMIZjA6I4xo', 'customer', 1, '2026-08-28 10:33:51', '2026-08-28 10:33:51'),
(6, 'Demo Customer One', 'demo.customer1@example.local', '$argon2id$v=19$m=19456,t=2,p=1$o/zFzzSCW1ha/koiUr6nWA$KqckiHiUy1hlcsHnBQrauRg5h2qGzboEr0QUQr+Mjbo', 'customer', 1, '2026-08-28 10:48:13', '2026-08-28 10:48:13'),
(7, 'Demo Customer Two', 'demo.customer2@example.local', '$argon2id$v=19$m=19456,t=2,p=1$2/Zsz0+C82jtmych96pgBg$YLxLplQZox3hN1mZ2Psb4X2gYPML77K3ctICeXXhSKg', 'customer', 1, '2026-08-28 10:48:13', '2026-08-28 10:48:13'),
(8, 'Amidu', 'amidu@gmail.com', '$argon2id$v=19$m=19456,t=2,p=1$DWcy85YqGS6zKj3VjiyoFQ$kBLEtrBHcfUvUpWTePtza5QRC3QqWGY5ZGkFFxDhCEA', 'customer', 1, '2026-08-28 12:48:33', '2026-08-28 12:48:33'),
(9, 'chanux', 'chsnux@gmail.com', '$argon2id$v=19$m=19456,t=2,p=1$kCqFW6XeHsgmzJC3nY6Cog$W6j2ZiOAV0IJXK6ZHNqoI7aS8XbOB0lkpUhqsjzCf28', 'customer', 1, '2026-08-28 15:45:05', '2026-08-28 15:45:05');

--
-- Indexes for dumped tables
--

--
-- Indexes for table `accounts`
--
ALTER TABLE `accounts`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `ix_accounts_account_number` (`account_number`),
  ADD KEY `ix_accounts_user_id` (`user_id`);

--
-- Indexes for table `security_logs`
--
ALTER TABLE `security_logs`
  ADD PRIMARY KEY (`id`),
  ADD KEY `ix_security_logs_user_id` (`user_id`),
  ADD KEY `ix_security_logs_created_at` (`created_at`),
  ADD KEY `ix_security_logs_event_type` (`event_type`);

--
-- Indexes for table `transactions`
--
ALTER TABLE `transactions`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `ix_transactions_reference` (`reference`),
  ADD KEY `ix_transactions_status` (`status`),
  ADD KEY `ix_transactions_created_at` (`created_at`),
  ADD KEY `ix_transactions_receiver_account_id` (`receiver_account_id`),
  ADD KEY `ix_transactions_sender_account_id` (`sender_account_id`);

--
-- Indexes for table `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `ix_users_email` (`email`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `accounts`
--
ALTER TABLE `accounts`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `security_logs`
--
ALTER TABLE `security_logs`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `transactions`
--
ALTER TABLE `transactions`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `users`
--
ALTER TABLE `users`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `accounts`
--
ALTER TABLE `accounts`
  ADD CONSTRAINT `accounts_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`);

--
-- Constraints for table `security_logs`
--
ALTER TABLE `security_logs`
  ADD CONSTRAINT `security_logs_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE SET NULL;

--
-- Constraints for table `transactions`
--
ALTER TABLE `transactions`
  ADD CONSTRAINT `transactions_ibfk_1` FOREIGN KEY (`sender_account_id`) REFERENCES `accounts` (`id`),
  ADD CONSTRAINT `transactions_ibfk_2` FOREIGN KEY (`receiver_account_id`) REFERENCES `accounts` (`id`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
